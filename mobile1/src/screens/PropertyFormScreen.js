import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  Alert,
  ScrollView,
  ActivityIndicator,
  Image,
} from 'react-native';
import { Picker } from '@react-native-picker/picker';
import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';
import { Ionicons } from '@expo/vector-icons';
import { useTranslation } from 'react-i18next';
import { translateBackendMessage } from '../utils/translateBackend';
import { propertiesAPI, dataAPI } from '../services/api';
import { COLORS, SHADOWS, SPACING, RADIUS } from '../theme/colors';

const PropertyFormScreen = ({ route, navigation }) => {
  const { t } = useTranslation();
  const { polygonId, immatriculationNumber, existingProperty } = route.params || {};
  
  const [formData, setFormData] = useState({
    owner_name: '',
    owner_phone: '',
    owner_sex: '',
    address: '',
    city: '',
    region: '',
    building_type: '',
    is_storey_building: false,
    floor_count: 1,
    room_count: 1,
    construction_material: '',
    estimated_area_sqm: '',
    verification_notes: '',
  });

  const [frontPhoto, setFrontPhoto] = useState(null);
  const [sidePhoto, setSidePhoto] = useState(null);
  const [loading, setLoading] = useState(false);
  const [regions, setRegions] = useState([]);
  const [taxEstimate, setTaxEstimate] = useState(null);
  const [propertyId, setPropertyId] = useState(null);
  const [isEditing, setIsEditing] = useState(false);

  useEffect(() => {
    if (existingProperty) {
      setFormData({
        owner_name: existingProperty.owner_name || '',
        owner_phone: existingProperty.owner_phone || '',
        owner_sex: existingProperty.owner_sex || '',
        address: existingProperty.address || '',
        city: existingProperty.city || '',
        region: existingProperty.region || '',
        building_type: existingProperty.building_type || '',
        is_storey_building: existingProperty.is_storey_building || false,
        floor_count: existingProperty.floor_count || 1,
        room_count: existingProperty.room_count || 1,
        construction_material: existingProperty.construction_material || '',
        estimated_area_sqm: existingProperty.estimated_area_sqm || '',
        verification_notes: existingProperty.verification_notes || '',
      });
      setPropertyId(existingProperty.id);
      setIsEditing(true);
    }
  }, [existingProperty]);

  // Load regions from backend
  useEffect(() => {
    dataAPI.getRegions()
      .then(data => setRegions(data || []))
      .catch(() => setRegions([]));
  }, []);

  // Lookup mercuriale tax estimate when city and area change
  useEffect(() => {
    if (formData.city && formData.estimated_area_sqm) {
      dataAPI.lookupMercuriale(formData.city, parseFloat(formData.estimated_area_sqm) || undefined)
        .then(data => setTaxEstimate(data))
        .catch(() => setTaxEstimate(null));
    } else {
      setTaxEstimate(null);
    }
  }, [formData.city, formData.estimated_area_sqm]);

  // Extract GPS coordinates from EXIF data, or fall back to device location
  const extractGPS = async (asset) => {
    const exif = asset.exif;
    let latitude = null;
    let longitude = null;

    if (exif) {
      // Android expo-image-picker returns GPSLatitude / GPSLongitude as signed numbers
      if (exif.GPSLatitude != null && exif.GPSLongitude != null) {
        latitude = exif.GPSLatitude;
        longitude = exif.GPSLongitude;
      }
    }

    // Fallback: grab the device's current location if EXIF has no GPS
    if (latitude == null || longitude == null) {
      try {
        const { status } = await Location.requestForegroundPermissionsAsync();
        if (status === 'granted') {
          const loc = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
          latitude = loc.coords.latitude;
          longitude = loc.coords.longitude;
        }
      } catch (_) { /* ignore */ }
    }

    return { ...asset, latitude, longitude };
  };

  const takePhoto = async (type) => {
    const permissionResult = await ImagePicker.requestCameraPermissionsAsync();
    
    if (permissionResult.granted === false) {
      Alert.alert(t('property.permissionRequired'), t('property.cameraRequired'));
      return;
    }

    const result = await ImagePicker.launchCameraAsync({
      allowsEditing: true,
      aspect: [4, 3],
      quality: 0.8,
      exif: true,
    });

    if (!result.canceled) {
      const photoWithGPS = await extractGPS(result.assets[0]);
      if (type === 'front') {
        setFrontPhoto(photoWithGPS);
      } else {
        setSidePhoto(photoWithGPS);
      }
    }
  };

  const handlePhotoSelection = async (type) => {
    takePhoto(type);
  };

  const validateForm = () => {
    if (!formData.owner_name) {
      Alert.alert(t('property.validationError'), t('property.ownerNameRequired'));
      return false;
    }
    if (!formData.owner_phone) {
      Alert.alert(t('property.validationError'), t('property.ownerPhoneRequired'));
      return false;
    }
    if (!formData.address) {
      Alert.alert(t('property.validationError'), t('property.addressRequired'));
      return false;
    }
    if (!frontPhoto || !sidePhoto) {
      Alert.alert(t('property.photosRequired'), t('property.capturePhotosMsg'));
      return false;
    }
    if (frontPhoto.latitude == null || frontPhoto.longitude == null) {
      Alert.alert(
        t('property.gpsMissing'),
        t('property.frontGpsMissing')
      );
      return false;
    }
    if (sidePhoto.latitude == null || sidePhoto.longitude == null) {
      Alert.alert(
        t('property.gpsMissing'),
        t('property.sideGpsMissing')
      );
      return false;
    }
    return true;
  };

  const handleSubmit = async () => {
    if (!validateForm()) {
      return;
    }

    setLoading(true);

    try {
      if (isEditing) {
        // Update existing property
        await propertiesAPI.update(propertyId, formData);
        
        // Upload photos
        await propertiesAPI.uploadPhotos(propertyId, frontPhoto, sidePhoto);
        
        Alert.alert(t('common.success'), t('property.updatedSuccess'), [
          { text: t('common.ok'), onPress: () => navigation.goBack() },
        ]);
      } else {
        // Create new property
        const propertyData = {
          polygon_id: polygonId,
          ...formData,
        };

        const response = await propertiesAPI.create(propertyData);
        setPropertyId(response.id);

        // Upload photos
        await propertiesAPI.uploadPhotos(response.id, frontPhoto, sidePhoto);

        Alert.alert(t('common.success'), t('property.savedSuccess'), [
          { text: t('common.ok'), onPress: () => navigation.goBack() },
        ]);
      }
    } catch (error) {
      console.error('Save error:', error);
      Alert.alert(
        t('common.error'),
        translateBackendMessage(error.response?.data?.detail) || t('property.saveFailed')
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>
          {isEditing ? t('property.editProperty') : t('property.newProperty')}
        </Text>
        <Text style={styles.subtitle}>
          {t('property.immatriculation')}{immatriculationNumber || t('common.na')}
        </Text>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t('property.ownerInfo')}</Text>
        
        <TextInput
          style={styles.input}
          placeholder={t('property.ownerName')}
          value={formData.owner_name}
          onChangeText={(text) => setFormData({ ...formData, owner_name: text })}
        />

        <TextInput
          style={styles.input}
          placeholder={t('property.ownerPhone')}
          value={formData.owner_phone}
          onChangeText={(text) => setFormData({ ...formData, owner_phone: text })}
          keyboardType="phone-pad"
        />

        <View style={styles.pickerContainer}>
          <Picker
            selectedValue={formData.owner_sex}
            onValueChange={(itemValue) => setFormData({ ...formData, owner_sex: itemValue })}
            style={styles.picker}
          >
            <Picker.Item label={t('property.selectSex')} value="" />
            <Picker.Item label={t('property.male')} value="Male" />
            <Picker.Item label={t('property.female')} value="Female" />
          </Picker>
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t('property.address')}</Text>
        
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder={t('property.fullAddress')}
          value={formData.address}
          onChangeText={(text) => setFormData({ ...formData, address: text })}
          multiline
          numberOfLines={3}
        />

        <TextInput
          style={styles.input}
          placeholder={t('property.cityCommune')}
          value={formData.city}
          onChangeText={(text) => setFormData({ ...formData, city: text })}
        />

        <View style={styles.pickerContainer}>
          <Picker
            selectedValue={formData.region}
            onValueChange={(itemValue) => setFormData({ ...formData, region: itemValue })}
            style={styles.picker}
          >
            <Picker.Item label={t('property.selectRegion')} value="" />
            {regions.map((r) => (
              <Picker.Item key={r.code || r.id} label={r.name} value={r.name} />
            ))}
          </Picker>
        </View>
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t('property.buildingDetails')}</Text>
        
        <View style={styles.pickerContainer}>
          <Picker
            selectedValue={formData.building_type}
            onValueChange={(itemValue) => setFormData({ ...formData, building_type: itemValue })}
            style={styles.picker}
          >
            <Picker.Item label={t('property.selectBuildingType')} value="" />
            <Picker.Item label={t('property.residential')} value="Residential" />
            <Picker.Item label={t('property.commercial')} value="Commercial" />
            <Picker.Item label={t('property.mixed')} value="Mixed" />
          </Picker>
        </View>

        <View style={styles.row}>
          <TouchableOpacity
            style={styles.checkboxContainer}
            onPress={() => setFormData({ ...formData, is_storey_building: !formData.is_storey_building })}
          >
            <View style={[styles.checkbox, formData.is_storey_building && styles.checkboxChecked]} />
            <Text style={styles.checkboxLabel}>{t('property.storeyBuilding')}</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.row}>
          <TextInput
            style={styles.halfInput}
            placeholder={t('property.floors')}
            value={formData.floor_count.toString()}
            onChangeText={(text) => setFormData({ ...formData, floor_count: parseInt(text) || 1 })}
            keyboardType="numeric"
          />

          <TextInput
            style={styles.halfInput}
            placeholder={t('property.rooms')}
            value={formData.room_count.toString()}
            onChangeText={(text) => setFormData({ ...formData, room_count: parseInt(text) || 1 })}
            keyboardType="numeric"
          />
        </View>

        <TextInput
          style={styles.input}
          placeholder={t('property.constructionMaterial')}
          value={formData.construction_material}
          onChangeText={(text) => setFormData({ ...formData, construction_material: text })}
        />

        <TextInput
          style={styles.input}
          placeholder={t('property.estimatedArea')}
          value={formData.estimated_area_sqm.toString()}
          onChangeText={(text) => setFormData({ ...formData, estimated_area_sqm: parseFloat(text) || 0 })}
          keyboardType="decimal-pad"
        />
      </View>

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t('property.photos')}</Text>
        
        <View style={styles.photoSection}>
          <View style={styles.photoContainer}>
            {frontPhoto ? (
              <>
                <Image source={{ uri: frontPhoto.uri }} style={styles.photo} />
                <Text style={styles.photoLabel}>{t('property.frontPhoto')}</Text>
                {frontPhoto.latitude != null && (
                  <View style={styles.gpsTag}>
                    <Ionicons name="location" size={12} color={COLORS.primary} />
                    <Text style={styles.gpsText}>
                      {frontPhoto.latitude.toFixed(6)}, {frontPhoto.longitude.toFixed(6)}
                    </Text>
                  </View>
                )}
              </>
            ) : (
              <View style={styles.photoPlaceholder}>
                <Ionicons name="camera-outline" size={28} color={COLORS.textMuted} />
                <Text style={styles.photoPlaceholderText}>{t('property.frontPhoto')}</Text>
              </View>
            )}
            <TouchableOpacity
              style={styles.photoButton}
              onPress={() => handlePhotoSelection('front')}
            >
              <Text style={styles.photoButtonText}>{frontPhoto ? t('property.retake') : t('property.capture')} {t('property.front')}</Text>
            </TouchableOpacity>
          </View>

          <View style={styles.photoContainer}>
            {sidePhoto ? (
              <>
                <Image source={{ uri: sidePhoto.uri }} style={styles.photo} />
                <Text style={styles.photoLabel}>{t('property.sidePhoto')}</Text>
                {sidePhoto.latitude != null && (
                  <View style={styles.gpsTag}>
                    <Ionicons name="location" size={12} color={COLORS.primary} />
                    <Text style={styles.gpsText}>
                      {sidePhoto.latitude.toFixed(6)}, {sidePhoto.longitude.toFixed(6)}
                    </Text>
                  </View>
                )}
              </>
            ) : (
              <View style={styles.photoPlaceholder}>
                <Ionicons name="camera-outline" size={28} color={COLORS.textMuted} />
                <Text style={styles.photoPlaceholderText}>{t('property.sidePhoto')}</Text>
              </View>
            )}
            <TouchableOpacity
              style={styles.photoButton}
              onPress={() => handlePhotoSelection('side')}
            >
              <Text style={styles.photoButtonText}>{sidePhoto ? t('property.retake') : t('property.capture')} {t('property.side')}</Text>
            </TouchableOpacity>
          </View>
        </View>
      </View>

      {/* Tax Estimate */}
      {taxEstimate ? (
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>{t('property.taxEstimate')}</Text>
          <View style={styles.taxCard}>
            <View style={styles.taxRow}>
              <Text style={styles.taxLabel}>{t('property.commune')}</Text>
              <Text style={styles.taxValue}>{taxEstimate.arrondissement}</Text>
            </View>
            <View style={styles.taxRow}>
              <Text style={styles.taxLabel}>{t('property.pricePerSqm')}</Text>
              <Text style={styles.taxValue}>{taxEstimate.prix_m2_fcfa?.toLocaleString()} {t('common.fcfa')}</Text>
            </View>
            {taxEstimate.estimated_annual_tax != null && (
              <View style={[styles.taxRow, styles.taxHighlight]}>
                <Text style={styles.taxLabelBold}>{t('property.annualTaxEst')}</Text>
                <Text style={styles.taxValueBold}>{taxEstimate.estimated_annual_tax?.toLocaleString()} {t('common.fcfa')}</Text>
              </View>
            )}
          </View>
        </View>
      ) : null}

      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t('property.verificationNotes')}</Text>
        <TextInput
          style={[styles.input, styles.textArea]}
          placeholder={t('property.addNotes')}
          value={formData.verification_notes}
          onChangeText={(text) => setFormData({ ...formData, verification_notes: text })}
          multiline
          numberOfLines={4}
        />
      </View>

      <View style={styles.buttonContainer}>
        <TouchableOpacity
          style={[styles.saveButton, loading && styles.saveButtonDisabled]}
          onPress={handleSubmit}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <Text style={styles.saveButtonText}>
              {isEditing ? t('property.updateProperty') : t('property.saveProperty')}
            </Text>
          )}
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  header: {
    backgroundColor: COLORS.primary,
    padding: SPACING.lg,
    alignItems: 'center',
  },
  title: {
    fontSize: 22,
    fontWeight: 'bold',
    color: COLORS.white,
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: COLORS.primaryMuted,
  },
  section: {
    backgroundColor: COLORS.surface,
    padding: SPACING.md,
    marginTop: SPACING.sm,
    marginHorizontal: SPACING.sm,
    borderRadius: RADIUS.md,
    ...SHADOWS.small,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: COLORS.primary,
    marginBottom: SPACING.md,
  },
  input: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.md,
    padding: 12,
    marginBottom: SPACING.md,
    fontSize: 15,
    color: COLORS.textPrimary,
    backgroundColor: COLORS.background,
  },
  textArea: {
    height: 80,
    textAlignVertical: 'top',
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: SPACING.md,
  },
  halfInput: {
    flex: 1,
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.md,
    padding: 12,
    fontSize: 15,
    marginHorizontal: 4,
    color: COLORS.textPrimary,
    backgroundColor: COLORS.background,
  },
  pickerContainer: {
    borderWidth: 1,
    borderColor: COLORS.border,
    borderRadius: RADIUS.md,
    marginBottom: SPACING.md,
    backgroundColor: COLORS.background,
  },
  picker: {
    height: 50,
    color: COLORS.textPrimary,
  },
  checkboxContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: SPACING.md,
  },
  checkbox: {
    width: 24,
    height: 24,
    borderWidth: 2,
    borderColor: COLORS.primary,
    marginRight: SPACING.sm,
    borderRadius: RADIUS.xs,
  },
  checkboxChecked: {
    backgroundColor: COLORS.primary,
  },
  checkboxLabel: {
    fontSize: 15,
    color: COLORS.textPrimary,
  },
  photoSection: {
    flexDirection: 'row',
    justifyContent: 'space-around',
  },
  photoContainer: {
    flex: 1,
    marginHorizontal: 4,
  },
  photo: {
    width: '100%',
    height: 150,
    borderRadius: RADIUS.md,
    marginBottom: SPACING.sm,
  },
  photoPlaceholder: {
    width: '100%',
    height: 150,
    backgroundColor: COLORS.background,
    borderRadius: RADIUS.md,
    borderWidth: 2,
    borderColor: COLORS.border,
    borderStyle: 'dashed',
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: SPACING.sm,
  },
  photoPlaceholderText: {
    color: COLORS.textMuted,
    fontSize: 13,
    marginTop: SPACING.xs,
  },
  photoLabel: {
    fontSize: 12,
    color: COLORS.textSecondary,
    textAlign: 'center',
    marginBottom: SPACING.sm,
  },
  photoButton: {
    backgroundColor: COLORS.primary,
    padding: SPACING.sm,
    borderRadius: RADIUS.sm,
    alignItems: 'center',
  },
  photoButtonText: {
    color: COLORS.white,
    fontSize: 12,
    fontWeight: '600',
  },
  buttonContainer: {
    padding: SPACING.md,
    marginHorizontal: SPACING.sm,
    marginTop: SPACING.sm,
    marginBottom: SPACING.xl,
  },
  saveButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    borderRadius: RADIUS.md,
    alignItems: 'center',
    ...SHADOWS.medium,
  },
  saveButtonDisabled: {
    backgroundColor: COLORS.primaryMuted,
  },
  saveButtonText: {
    color: COLORS.white,
    fontSize: 18,
    fontWeight: '700',
  },
  // Tax estimate
  taxCard: {
    backgroundColor: COLORS.accentLight,
    borderRadius: RADIUS.md,
    padding: SPACING.md,
    borderLeftWidth: 3,
    borderLeftColor: COLORS.accent,
  },
  taxRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: SPACING.xs,
  },
  taxLabel: {
    fontSize: 14,
    color: COLORS.textSecondary,
  },
  taxValue: {
    fontSize: 14,
    fontWeight: '500',
    color: COLORS.textPrimary,
  },
  taxHighlight: {
    borderTopWidth: 1,
    borderTopColor: COLORS.accent,
    marginTop: SPACING.xs,
    paddingTop: SPACING.sm,
  },
  taxLabelBold: {
    fontSize: 15,
    fontWeight: '700',
    color: COLORS.accentDark,
  },
  taxValueBold: {
    fontSize: 15,
    fontWeight: '700',
    color: COLORS.primary,
  },
  gpsTag: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.primaryLight || '#E8F5E9',
    paddingHorizontal: 6,
    paddingVertical: 3,
    borderRadius: RADIUS.xs,
    marginBottom: SPACING.xs,
    alignSelf: 'center',
  },
  gpsText: {
    fontSize: 10,
    color: COLORS.primary,
    marginLeft: 3,
    fontFamily: 'monospace',
  },
});

export default PropertyFormScreen;
