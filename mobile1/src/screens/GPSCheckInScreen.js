import React, { useState, useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  ScrollView,
} from 'react-native';
import MapView, { Marker } from 'react-native-maps';
import * as Location from 'expo-location';
import { Ionicons } from '@expo/vector-icons';
import { useTranslation } from 'react-i18next';
import { translateBackendMessage } from '../utils/translateBackend';
import { locationAPI, propertiesAPI } from '../services/api';
import { COLORS, SHADOWS, SPACING, RADIUS } from '../theme/colors';

const GPSCheckInScreen = ({ route, navigation }) => {
  const { t } = useTranslation();
  const [location, setLocation] = useState(null);
  const [permission, setPermission] = useState(null);
  const [loading, setLoading] = useState(false);
  const [matchedPolygon, setMatchedPolygon] = useState(null);
  const [nearbyPolygons, setNearbyPolygons] = useState([]);
  const [gpsAccuracy, setGpsAccuracy] = useState(null);
  const mapRef = useRef(null);

  const { polygonId, immatriculationNumber } = route.params || {};

  useEffect(() => {
    requestPermission();
  }, []);

  useEffect(() => {
    if (permission === 'granted') {
      getCurrentLocation();
    }
  }, [permission]);

  const requestPermission = async () => {
    const { status } = await Location.requestForegroundPermissionsAsync();
    setPermission(status);
  };

  const getCurrentLocation = async () => {
    try {
      setLoading(true);
      const currentLocation = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.High,
      });
      
      const loc = {
        latitude: currentLocation.coords.latitude,
        longitude: currentLocation.coords.longitude,
        altitude: currentLocation.coords.altitude || 0,
        accuracy: currentLocation.coords.accuracy || 0,
      };
      
      setLocation(loc);
      setGpsAccuracy(currentLocation.coords.accuracy || 0);
      
      // Auto-check if polygon was passed from nearby selection
      if (polygonId) {
        handlePolygonMatch({
          id: polygonId,
          immatriculation_number: immatriculationNumber,
        });
      } else {
        // Otherwise, try to find matching polygon
        await checkLocation(loc);
      }
    } catch (error) {
      Alert.alert(t('common.error'), t('gps.unableToGetLocation'));
      console.error('Location error:', error);
    } finally {
      setLoading(false);
    }
  };

  const checkLocation = async (loc) => {
    const coords = loc || location;
    if (!coords) {
      Alert.alert(t('common.error'), t('gps.waitForGps'));
      return;
    }

    try {
      setLoading(true);
      const result = await locationAPI.checkIn(
        coords.latitude,
        coords.longitude,
        coords.altitude,
        coords.accuracy
      );

      if (result.matched) {
        setMatchedPolygon({
          id: result.polygon_id,
          immatriculation_number: result.immatriculation_number,
          distance: result.distance_meters,
        });
        Alert.alert(t('common.success'), translateBackendMessage(result.message));
      } else {
        // Try to get nearby polygons
        const nearby = await locationAPI.getNearbyPolygons(
          coords.latitude,
          coords.longitude,
          100,
          5
        );
        setNearbyPolygons(nearby.polygons || []);
        Alert.alert(t('common.info'), translateBackendMessage(result.message));
      }
    } catch (error) {
      Alert.alert(t('common.error'), t('gps.failedCheckLocation'));
      console.error('Check-in error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handlePolygonMatch = (polygon) => {
    setMatchedPolygon(polygon);
    
    // Check if property already exists
    propertiesAPI.getById(polygon.id)
      .then((property) => {
        // Property exists, show view property option
        navigation.navigate('PropertyForm', {
          polygonId: polygon.id,
          immatriculationNumber: polygon.immatriculation_number,
          existingProperty: property,
        });
      })
      .catch((error) => {
        // No property exists, navigate to form
        if (error.response?.status === 404) {
          navigation.navigate('PropertyForm', {
            polygonId: polygon.id,
            immatriculationNumber: polygon.immatriculation_number,
          });
        }
      });
  };

  const handleSelectNearbyPolygon = (polygon) => {
    handlePolygonMatch(polygon);
  };

  if (permission === 'denied') {
    return (
      <View style={styles.centerContainer}>
        <Ionicons name="location-off" size={48} color={COLORS.danger} />
        <Text style={styles.errorText}>{t('gps.locationPermRequired')}</Text>
        <TouchableOpacity
          style={styles.button}
          onPress={requestPermission}
        >
          <Text style={styles.buttonText}>{t('gps.grantPermission')}</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {location ? (
        <MapView
          ref={mapRef}
          style={styles.map}
          region={{
            latitude: location.latitude,
            longitude: location.longitude,
            latitudeDelta: 0.005,
            longitudeDelta: 0.005,
          }}
        >
          <Marker
            coordinate={{
              latitude: location.latitude,
              longitude: location.longitude,
            }}
            title={t('gps.yourLocation')}
            description={`${t('gps.accuracy')}: ${gpsAccuracy?.toFixed(2)}m`}
          />
        </MapView>
      ) : (
        <View style={styles.mapPlaceholder}>
          <Ionicons name="map-outline" size={40} color={COLORS.textMuted} />
          <Text style={styles.mapPlaceholderText}>{t('gps.waitingSignal')}</Text>
        </View>
      )}

      <View style={styles.infoCard}>
        <View style={styles.infoRow}>
          <View style={styles.infoItem}>
            <Ionicons name="navigate-circle" size={18} color={COLORS.primary} />
            <Text style={styles.infoLabel}>{t('gps.accuracy')}</Text>
            <Text style={styles.infoValue}>{gpsAccuracy ? `${gpsAccuracy.toFixed(1)}m` : '—'}</Text>
          </View>
          <View style={styles.infoItem}>
            <Ionicons name="location" size={18} color={COLORS.accent} />
            <Text style={styles.infoLabel}>{t('gps.lat')}</Text>
            <Text style={styles.infoValue}>{location ? location.latitude.toFixed(6) : '—'}</Text>
          </View>
          <View style={styles.infoItem}>
            <Ionicons name="location" size={18} color={COLORS.danger} />
            <Text style={styles.infoLabel}>{t('gps.lng')}</Text>
            <Text style={styles.infoValue}>{location ? location.longitude.toFixed(6) : '—'}</Text>
          </View>
        </View>
      </View>

      {matchedPolygon ? (
        <View style={styles.matchedCard}>
          <View style={styles.matchedHeader}>
            <Ionicons name="checkmark-circle" size={24} color={COLORS.white} />
            <Text style={styles.matchedTitle}>{t('gps.polygonMatched')}</Text>
          </View>
          <Text style={styles.matchedText}>
            {t('gps.immatriculation')}{matchedPolygon.immatriculation_number || t('common.na')}
          </Text>
          {matchedPolygon.distance != null && (
            <Text style={styles.matchedText}>
              {t('gps.distance')}{matchedPolygon.distance.toFixed(2)}m
            </Text>
          )}
          <TouchableOpacity
            style={styles.fillFormButton}
            onPress={() => handlePolygonMatch(matchedPolygon)}
            activeOpacity={0.8}
          >
            <Ionicons name="document-text" size={18} color={COLORS.primary} />
            <Text style={styles.fillFormButtonText}>{t('gps.fillPropertyForm')}</Text>
          </TouchableOpacity>
        </View>
      ) : nearbyPolygons.length > 0 ? (
        <ScrollView style={styles.nearbyList}>
          <Text style={styles.nearbyTitle}>{t('gps.nearbyPolygons')}</Text>
          {nearbyPolygons.map((polygon, index) => (
            <TouchableOpacity
              key={index}
              style={styles.nearbyItem}
              onPress={() => handleSelectNearbyPolygon(polygon)}
              activeOpacity={0.7}
            >
              <View style={styles.nearbyLeft}>
                <Ionicons name="shapes-outline" size={20} color={COLORS.primary} />
              </View>
              <View style={styles.nearbyInfo}>
                <Text style={styles.nearbyText}>
                  {polygon.immatriculation_number || t('common.na')}
                </Text>
                <Text style={styles.nearbyDistance}>
                  {polygon.distance_meters.toFixed(2)}m{t('gps.away')}
                </Text>
              </View>
              <Ionicons name="chevron-forward" size={18} color={COLORS.textMuted} />
            </TouchableOpacity>
          ))}
        </ScrollView>
      ) : null}

      <View style={styles.buttonContainer}>
        <TouchableOpacity
          style={[styles.button, loading && styles.buttonDisabled]}
          onPress={location ? checkLocation : getCurrentLocation}
          disabled={loading}
          activeOpacity={0.8}
        >
          {loading ? (
            <ActivityIndicator color={COLORS.white} />
          ) : (
            <View style={styles.buttonInner}>
              <Ionicons name={location ? 'search' : 'locate'} size={20} color={COLORS.white} />
              <Text style={styles.buttonText}>
                {location ? t('gps.checkLocation') : t('gps.getGpsSignal')}
              </Text>
            </View>
          )}
        </TouchableOpacity>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: SPACING.lg,
    backgroundColor: COLORS.background,
  },
  errorText: {
    fontSize: 16,
    color: COLORS.danger,
    marginTop: SPACING.md,
    marginBottom: SPACING.lg,
    textAlign: 'center',
  },
  map: {
    height: 280,
    width: '100%',
  },
  mapPlaceholder: {
    height: 280,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: COLORS.border,
  },
  mapPlaceholderText: {
    color: COLORS.textSecondary,
    marginTop: SPACING.sm,
    fontSize: 14,
  },
  infoCard: {
    backgroundColor: COLORS.surface,
    paddingVertical: SPACING.md,
    paddingHorizontal: SPACING.md,
    marginHorizontal: SPACING.sm,
    marginTop: SPACING.sm,
    borderRadius: RADIUS.md,
    ...SHADOWS.small,
  },
  infoRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
  },
  infoItem: {
    alignItems: 'center',
  },
  infoLabel: {
    fontSize: 11,
    color: COLORS.textMuted,
    marginTop: 2,
  },
  infoValue: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.textPrimary,
    marginTop: 2,
  },
  matchedCard: {
    backgroundColor: COLORS.primary,
    padding: SPACING.md,
    marginHorizontal: SPACING.sm,
    marginTop: SPACING.sm,
    borderRadius: RADIUS.md,
    ...SHADOWS.medium,
  },
  matchedHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: SPACING.sm,
  },
  matchedTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: COLORS.white,
    marginLeft: SPACING.sm,
  },
  matchedText: {
    fontSize: 14,
    color: COLORS.primaryMuted,
    marginBottom: 4,
  },
  fillFormButton: {
    backgroundColor: COLORS.white,
    paddingVertical: 12,
    paddingHorizontal: SPACING.lg,
    borderRadius: RADIUS.md,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: SPACING.md,
    ...SHADOWS.small,
  },
  fillFormButtonText: {
    color: COLORS.primary,
    fontSize: 16,
    fontWeight: 'bold',
    marginLeft: SPACING.sm,
  },
  nearbyList: {
    maxHeight: 160,
    marginHorizontal: SPACING.sm,
    marginTop: SPACING.sm,
  },
  nearbyTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: COLORS.textPrimary,
    marginBottom: SPACING.sm,
  },
  nearbyItem: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    padding: SPACING.md,
    marginBottom: SPACING.sm,
    borderRadius: RADIUS.md,
    ...SHADOWS.small,
  },
  nearbyLeft: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: COLORS.primaryLight,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: SPACING.md,
  },
  nearbyInfo: {
    flex: 1,
  },
  nearbyText: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.primary,
  },
  nearbyDistance: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
  buttonContainer: {
    padding: SPACING.md,
    backgroundColor: COLORS.surface,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
  },
  button: {
    backgroundColor: COLORS.primary,
    paddingVertical: 15,
    borderRadius: RADIUS.md,
    alignItems: 'center',
    ...SHADOWS.medium,
  },
  buttonDisabled: {
    backgroundColor: COLORS.primaryMuted,
  },
  buttonInner: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  buttonText: {
    color: COLORS.white,
    fontSize: 16,
    fontWeight: '700',
    marginLeft: SPACING.sm,
  },
});

export default GPSCheckInScreen;
