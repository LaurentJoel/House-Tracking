import React, { useState, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  RefreshControl,
  TextInput,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import { useTranslation } from 'react-i18next';
import { translateStatus, translateBuildingType } from '../utils/translateBackend';
import { propertiesAPI } from '../services/api';
import { COLORS, SHADOWS, SPACING, RADIUS } from '../theme/colors';

const PropertiesListScreen = ({ navigation }) => {
  const { t } = useTranslation();
  const [properties, setProperties] = useState([]);
  const [filteredProperties, setFilteredProperties] = useState([]);
  const [refreshing, setRefreshing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  const loadProperties = async () => {
    try {
      const data = await propertiesAPI.getAll(0, 200);
      const list = Array.isArray(data) ? data : (data.properties || []);
      setProperties(list);
      setFilteredProperties(list);
    } catch (err) {
      console.log('Properties load error:', err.message);
      setProperties([]);
      setFilteredProperties([]);
    } finally {
      setLoading(false);
    }
  };

  useFocusEffect(
    useCallback(() => {
      loadProperties();
    }, [])
  );

  const onRefresh = async () => {
    setRefreshing(true);
    await loadProperties();
    setRefreshing(false);
  };

  const handleSearch = (query) => {
    setSearchQuery(query);
    if (!query.trim()) {
      setFilteredProperties(properties);
      return;
    }
    const q = query.toLowerCase();
    setFilteredProperties(
      properties.filter(p =>
        (p.owner_name || '').toLowerCase().includes(q) ||
        (p.address || '').toLowerCase().includes(q) ||
        (p.city || '').toLowerCase().includes(q) ||
        (p.immatriculation_number || '').toLowerCase().includes(q)
      )
    );
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'verified': return COLORS.success;
      case 'rejected': return COLORS.danger;
      case 'pending': return COLORS.statusPending;
      default: return COLORS.statusPending;
    }
  };

  const getStatusBg = (status) => {
    switch (status) {
      case 'verified': return COLORS.successLight;
      case 'rejected': return COLORS.dangerLight;
      default: return COLORS.accentLight;
    }
  };

  const getBuildingIcon = (type) => {
    switch (type) {
      case 'Commercial': return 'business';
      case 'Mixed': return 'layers';
      default: return 'home';
    }
  };

  const renderProperty = ({ item }) => (
    <TouchableOpacity style={styles.card} activeOpacity={0.7}>
      <View style={styles.cardLeft}>
        <View style={styles.cardIconBg}>
          <Ionicons name={getBuildingIcon(item.building_type)} size={22} color={COLORS.primary} />
        </View>
      </View>
      <View style={styles.cardContent}>
        <Text style={styles.ownerName} numberOfLines={1}>
          {item.owner_name || t('dashboard.unknownOwner')}
        </Text>
        <View style={styles.cardRow}>
          <Ionicons name="location-outline" size={14} color={COLORS.textMuted} />
          <Text style={styles.cardSubtext} numberOfLines={1}>
            {item.address || item.city || t('dashboard.noAddress')}
          </Text>
        </View>
        <View style={styles.cardRow}>
          <Ionicons name="call-outline" size={14} color={COLORS.textMuted} />
          <Text style={styles.cardSubtext}>{item.owner_phone || t('common.na')}</Text>
        </View>
      </View>
      <View style={styles.cardRight}>
        <View style={[styles.statusBadge, { backgroundColor: getStatusBg(item.verification_status) }]}>
          <Text style={[styles.statusText, { color: getStatusColor(item.verification_status) }]}>
            {translateStatus(item.verification_status)}
          </Text>
        </View>
        {item.building_type ? (
          <Text style={styles.buildingType}>{translateBuildingType(item.building_type)}</Text>
        ) : null}
      </View>
    </TouchableOpacity>
  );

  const renderEmpty = () => (
    <View style={styles.emptyContainer}>
      <Ionicons name="file-tray-outline" size={64} color={COLORS.textMuted} />
      <Text style={styles.emptyTitle}>{t('propertyList.noPropertiesFound')}</Text>
      <Text style={styles.emptySubtext}>
        {searchQuery ? t('propertyList.tryDifferentSearch') : t('propertyList.startCheckIn')}
      </Text>
    </View>
  );

  return (
    <View style={styles.container}>
      {/* Search Bar */}
      <View style={styles.searchContainer}>
        <View style={styles.searchBar}>
          <Ionicons name="search" size={20} color={COLORS.textMuted} />
          <TextInput
            style={styles.searchInput}
            placeholder={t('propertyList.searchPlaceholder')}
            placeholderTextColor={COLORS.textMuted}
            value={searchQuery}
            onChangeText={handleSearch}
          />
          {searchQuery ? (
            <TouchableOpacity onPress={() => handleSearch('')}>
              <Ionicons name="close-circle" size={20} color={COLORS.textMuted} />
            </TouchableOpacity>
          ) : null}
        </View>
        <Text style={styles.resultCount}>
          {t('propertyList.property', { count: filteredProperties.length })}
        </Text>
      </View>

      <FlatList
        data={filteredProperties}
        renderItem={renderProperty}
        keyExtractor={(item, index) => item.id?.toString() || index.toString()}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[COLORS.primary]} />
        }
        ListEmptyComponent={!loading ? renderEmpty : null}
        showsVerticalScrollIndicator={false}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  searchContainer: {
    backgroundColor: COLORS.surface,
    paddingHorizontal: SPACING.md,
    paddingTop: SPACING.md,
    paddingBottom: SPACING.sm,
    ...SHADOWS.small,
  },
  searchBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.background,
    borderRadius: RADIUS.md,
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.sm,
  },
  searchInput: {
    flex: 1,
    fontSize: 15,
    color: COLORS.textPrimary,
    marginLeft: SPACING.sm,
    paddingVertical: 4,
  },
  resultCount: {
    fontSize: 12,
    color: COLORS.textMuted,
    marginTop: SPACING.sm,
  },
  listContent: {
    padding: SPACING.md,
    paddingBottom: SPACING.xxl,
  },
  // Card
  card: {
    flexDirection: 'row',
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    padding: SPACING.md,
    marginBottom: SPACING.sm,
    ...SHADOWS.small,
  },
  cardLeft: {
    marginRight: SPACING.md,
    justifyContent: 'center',
  },
  cardIconBg: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: COLORS.primaryLight,
    justifyContent: 'center',
    alignItems: 'center',
  },
  cardContent: {
    flex: 1,
    justifyContent: 'center',
  },
  ownerName: {
    fontSize: 15,
    fontWeight: '600',
    color: COLORS.textPrimary,
    marginBottom: 4,
  },
  cardRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 2,
  },
  cardSubtext: {
    fontSize: 13,
    color: COLORS.textSecondary,
    marginLeft: 4,
    flex: 1,
  },
  cardRight: {
    justifyContent: 'center',
    alignItems: 'flex-end',
    marginLeft: SPACING.sm,
  },
  statusBadge: {
    paddingHorizontal: SPACING.sm,
    paddingVertical: SPACING.xs,
    borderRadius: RADIUS.sm,
    marginBottom: 4,
  },
  statusText: {
    fontSize: 11,
    fontWeight: '600',
    textTransform: 'capitalize',
  },
  buildingType: {
    fontSize: 11,
    color: COLORS.textMuted,
  },
  // Empty
  emptyContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingTop: 80,
  },
  emptyTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: COLORS.textSecondary,
    marginTop: SPACING.md,
  },
  emptySubtext: {
    fontSize: 14,
    color: COLORS.textMuted,
    marginTop: SPACING.xs,
    textAlign: 'center',
  },
});

export default PropertiesListScreen;
