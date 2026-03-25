import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  Image,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useFocusEffect } from '@react-navigation/native';
import { useTranslation } from 'react-i18next';
import { translateStatus } from '../utils/translateBackend';
import { useAuth } from '../context/AuthContext';
import { propertiesAPI, dataAPI } from '../services/api';
import { COLORS, SHADOWS, SPACING, RADIUS } from '../theme/colors';

const DashboardScreen = ({ navigation }) => {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [stats, setStats] = useState({
    total: 0,
    today: 0,
    pending: 0,
  });
  const [dbStats, setDbStats] = useState(null);
  const [recentProperties, setRecentProperties] = useState([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    try {
      // Load properties
      const properties = await propertiesAPI.getAll(0, 100);
      const list = Array.isArray(properties) ? properties : (properties.properties || []);

      const today = new Date().toISOString().split('T')[0];
      const todayCount = list.filter(p => {
        const created = p.created_at || p.createdAt || '';
        return created.startsWith(today);
      }).length;

      setStats({
        total: list.length,
        today: todayCount,
        pending: list.filter(p => p.verification_status === 'pending' || !p.verification_status).length,
      });
      setRecentProperties(list.slice(0, 5));
    } catch (err) {
      console.log('Dashboard properties error:', err.message);
    }

    try {
      // Load database stats
      const s = await dataAPI.getStats();
      setDbStats(s);
    } catch (err) {
      console.log('Dashboard stats error:', err.message);
    }
  };

  useFocusEffect(
    useCallback(() => {
      loadData();
    }, [])
  );

  const onRefresh = async () => {
    setRefreshing(true);
    await loadData();
    setRefreshing(false);
  };

  const getGreeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return t('dashboard.goodMorning');
    if (hour < 17) return t('dashboard.goodAfternoon');
    return t('dashboard.goodEvening');
  };

  const StatCard = ({ icon, label, value, color }) => (
    <View style={[styles.statCard, { borderLeftColor: color }]}>
      <View style={[styles.statIconBg, { backgroundColor: color + '18' }]}>
        <Ionicons name={icon} size={22} color={color} />
      </View>
      <Text style={styles.statValue}>{value}</Text>
      <Text style={styles.statLabel}>{label}</Text>
    </View>
  );

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[COLORS.primary]} />}
      showsVerticalScrollIndicator={false}
    >
      {/* Welcome Banner */}
      <View style={styles.banner}>
        <View style={styles.bannerContent}>
          <Text style={styles.greeting}>{getGreeting()}</Text>
          <Text style={styles.userName}>{user?.full_name || user?.username || t('dashboard.agent')}</Text>
          <Text style={styles.bannerSub}>{t('dashboard.banner')}</Text>
        </View>
        <Image
          source={require('../../assets/dgi-logo.png')}
          style={styles.bannerLogo}
          resizeMode="contain"
        />
      </View>

      {/* Stats Row */}
      <View style={styles.statsRow}>
        <StatCard icon="home" label={t('dashboard.total')} value={stats.total} color={COLORS.primary} />
        <StatCard icon="today" label={t('dashboard.today')} value={stats.today} color={COLORS.accent} />
        <StatCard icon="time" label={t('dashboard.pending')} value={stats.pending} color={COLORS.statusPending} />
      </View>

      {/* Quick Actions */}
      <Text style={styles.sectionTitle}>{t('dashboard.quickActions')}</Text>
      <View style={styles.actionsRow}>
        <TouchableOpacity
          style={styles.actionCard}
          onPress={() => navigation.navigate('GPSCheckInTab')}
          activeOpacity={0.7}
        >
          <View style={[styles.actionIcon, { backgroundColor: COLORS.primary + '15' }]}>
            <Ionicons name="location" size={28} color={COLORS.primary} />
          </View>
          <Text style={styles.actionLabel}>{t('dashboard.gpsCheckIn')}</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={styles.actionCard}
          onPress={() => navigation.navigate('PropertiesTab')}
          activeOpacity={0.7}
        >
          <View style={[styles.actionIcon, { backgroundColor: COLORS.accent + '20' }]}>
            <Ionicons name="list" size={28} color={COLORS.accentDark} />
          </View>
          <Text style={styles.actionLabel}>{t('dashboard.myProperties')}</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={styles.actionCard}
          onPress={() => navigation.navigate('ProfileTab')}
          activeOpacity={0.7}
        >
          <View style={[styles.actionIcon, { backgroundColor: COLORS.danger + '12' }]}>
            <Ionicons name="person" size={28} color={COLORS.danger} />
          </View>
          <Text style={styles.actionLabel}>{t('dashboard.profile')}</Text>
        </TouchableOpacity>
      </View>

      {/* Recent Properties */}
      <Text style={styles.sectionTitle}>{t('dashboard.recentSubmissions')}</Text>
      {recentProperties.length === 0 ? (
        <View style={styles.emptyCard}>
          <Ionicons name="document-text-outline" size={40} color={COLORS.textMuted} />
          <Text style={styles.emptyText}>{t('dashboard.noProperties')}</Text>
          <Text style={styles.emptySubtext}>{t('dashboard.startCheckIn')}</Text>
        </View>
      ) : (
        recentProperties.map((prop, idx) => (
          <View key={idx} style={styles.propertyCard}>
            <View style={styles.propertyLeft}>
              <View style={styles.propertyIconBg}>
                <Ionicons name="home" size={20} color={COLORS.primary} />
              </View>
            </View>
            <View style={styles.propertyInfo}>
              <Text style={styles.propertyName} numberOfLines={1}>
                {prop.owner_name || t('dashboard.unknownOwner')}
              </Text>
              <Text style={styles.propertyAddr} numberOfLines={1}>
                {prop.address || prop.city || t('dashboard.noAddress')}
              </Text>
            </View>
            <View style={[
              styles.statusBadge,
              { backgroundColor: prop.verification_status === 'verified' ? COLORS.successLight : COLORS.accentLight }
            ]}>
              <Text style={[
                styles.statusText,
                { color: prop.verification_status === 'verified' ? COLORS.success : COLORS.statusPending }
              ]}>
                {translateStatus(prop.verification_status)}
              </Text>
            </View>
          </View>
        ))
      )}

      {/* Database Overview */}
      {dbStats ? (
        <>
          <Text style={styles.sectionTitle}>{t('dashboard.dbOverview')}</Text>
          <View style={styles.dbStatsGrid}>
            <View style={styles.dbStatItem}>
              <Text style={styles.dbStatValue}>{(dbStats.polygons_total || 0).toLocaleString()}</Text>
              <Text style={styles.dbStatLabel}>{t('dashboard.polygons')}</Text>
            </View>
            <View style={styles.dbStatItem}>
              <Text style={styles.dbStatValue}>{(dbStats.admin_boundaries || 0).toLocaleString()}</Text>
              <Text style={styles.dbStatLabel}>{t('dashboard.adminAreas')}</Text>
            </View>
            <View style={styles.dbStatItem}>
              <Text style={styles.dbStatValue}>{(dbStats.mercuriale_prices || 0).toLocaleString()}</Text>
              <Text style={styles.dbStatLabel}>{t('dashboard.mercuriale')}</Text>
            </View>
            <View style={styles.dbStatItem}>
              <Text style={styles.dbStatValue}>{(dbStats.airbnb_total || 0).toLocaleString()}</Text>
              <Text style={styles.dbStatLabel}>{t('dashboard.airbnb')}</Text>
            </View>
          </View>
        </>
      ) : null}

      <View style={{ height: SPACING.xl }} />
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  content: {
    padding: SPACING.md,
  },
  // Banner
  banner: {
    backgroundColor: COLORS.primary,
    borderRadius: RADIUS.lg,
    padding: SPACING.lg,
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: SPACING.lg,
    ...SHADOWS.medium,
  },
  bannerContent: {
    flex: 1,
  },
  greeting: {
    fontSize: 14,
    color: COLORS.primaryMuted,
    marginBottom: 2,
  },
  userName: {
    fontSize: 22,
    fontWeight: 'bold',
    color: COLORS.white,
    marginBottom: 4,
  },
  bannerSub: {
    fontSize: 12,
    color: COLORS.primaryMuted,
  },
  bannerLogo: {
    width: 60,
    height: 60,
    borderRadius: 12,
    backgroundColor: COLORS.white,
  },
  // Stats
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: SPACING.lg,
  },
  statCard: {
    flex: 1,
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    padding: SPACING.md,
    marginHorizontal: 4,
    alignItems: 'center',
    borderLeftWidth: 3,
    ...SHADOWS.small,
  },
  statIconBg: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: SPACING.sm,
  },
  statValue: {
    fontSize: 24,
    fontWeight: 'bold',
    color: COLORS.textPrimary,
  },
  statLabel: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
  // Section
  sectionTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: COLORS.textPrimary,
    marginBottom: SPACING.md,
  },
  // Actions
  actionsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: SPACING.lg,
  },
  actionCard: {
    flex: 1,
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    padding: SPACING.md,
    alignItems: 'center',
    marginHorizontal: 4,
    ...SHADOWS.small,
  },
  actionIcon: {
    width: 52,
    height: 52,
    borderRadius: 26,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: SPACING.sm,
  },
  actionLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: COLORS.textPrimary,
    textAlign: 'center',
  },
  // Empty
  emptyCard: {
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    padding: SPACING.xl,
    alignItems: 'center',
    ...SHADOWS.small,
  },
  emptyText: {
    fontSize: 16,
    fontWeight: '600',
    color: COLORS.textSecondary,
    marginTop: SPACING.md,
  },
  emptySubtext: {
    fontSize: 13,
    color: COLORS.textMuted,
    marginTop: SPACING.xs,
  },
  // Property cards
  propertyCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    padding: SPACING.md,
    marginBottom: SPACING.sm,
    ...SHADOWS.small,
  },
  propertyLeft: {
    marginRight: SPACING.md,
  },
  propertyIconBg: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: COLORS.primaryLight,
    justifyContent: 'center',
    alignItems: 'center',
  },
  propertyInfo: {
    flex: 1,
  },
  propertyName: {
    fontSize: 15,
    fontWeight: '600',
    color: COLORS.textPrimary,
  },
  propertyAddr: {
    fontSize: 13,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
  statusBadge: {
    paddingHorizontal: SPACING.sm,
    paddingVertical: SPACING.xs,
    borderRadius: RADIUS.sm,
  },
  statusText: {
    fontSize: 11,
    fontWeight: '600',
    textTransform: 'capitalize',
  },
  // DB Stats
  dbStatsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    marginBottom: SPACING.lg,
  },
  dbStatItem: {
    width: '48%',
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    padding: SPACING.md,
    alignItems: 'center',
    marginBottom: SPACING.sm,
    ...SHADOWS.small,
  },
  dbStatValue: {
    fontSize: 20,
    fontWeight: 'bold',
    color: COLORS.primary,
  },
  dbStatLabel: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
});

export default DashboardScreen;
