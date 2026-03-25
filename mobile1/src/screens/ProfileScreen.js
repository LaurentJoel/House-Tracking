import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  Image,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { COLORS, SHADOWS, SPACING, RADIUS } from '../theme/colors';

const ProfileScreen = () => {
  const { t, i18n } = useTranslation();
  const { user, logout } = useAuth();

  const toggleLanguage = () => {
    const newLang = i18n.language === 'fr' ? 'en' : 'fr';
    i18n.changeLanguage(newLang);
  };

  const handleLogout = () => {
    Alert.alert(
      t('auth.logout'),
      t('profileScreen.logoutConfirm'),
      [
        { text: t('common.cancel'), style: 'cancel' },
        { text: t('auth.logout'), style: 'destructive', onPress: logout },
      ]
    );
  };

  const ProfileItem = ({ icon, label, value }) => (
    <View style={styles.profileItem}>
      <View style={styles.profileItemLeft}>
        <View style={styles.profileItemIcon}>
          <Ionicons name={icon} size={20} color={COLORS.primary} />
        </View>
        <Text style={styles.profileItemLabel}>{label}</Text>
      </View>
      <Text style={styles.profileItemValue} numberOfLines={1}>{value || t('common.notSet')}</Text>
    </View>
  );

  const MenuItem = ({ icon, label, value, color, onPress }) => (
    <TouchableOpacity style={styles.menuItem} onPress={onPress} activeOpacity={0.7}>
      <View style={[styles.menuItemIcon, { backgroundColor: (color || COLORS.primary) + '15' }]}>
        <Ionicons name={icon} size={20} color={color || COLORS.primary} />
      </View>
      <Text style={[styles.menuItemLabel, color && { color }]}>{label}</Text>
      {value ? <Text style={styles.menuItemValue}>{value}</Text> : null}
      <Ionicons name="chevron-forward" size={18} color={COLORS.textMuted} />
    </TouchableOpacity>
  );

  return (
    <ScrollView style={styles.container} showsVerticalScrollIndicator={false}>
      {/* Header Card */}
      <View style={styles.headerCard}>
        <View style={styles.avatarContainer}>
          <View style={styles.avatar}>
            <Text style={styles.avatarText}>
              {(user?.full_name || user?.username || 'A').charAt(0).toUpperCase()}
            </Text>
          </View>
        </View>
        <Text style={styles.userName}>{user?.full_name || user?.username || t('dashboard.agent')}</Text>
        <Text style={styles.userRole}>{t('profileScreen.fieldAgent')}</Text>
        <View style={styles.badgeRow}>
          <View style={styles.badge}>
            <Ionicons name="shield-checkmark" size={14} color={COLORS.success} />
            <Text style={styles.badgeText}>{t('profileScreen.active')}</Text>
          </View>
        </View>
      </View>

      {/* Profile Info */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t('profileScreen.accountInfo')}</Text>
        <ProfileItem icon="person-outline" label={t('profileScreen.username')} value={user?.username} />
        <ProfileItem icon="mail-outline" label={t('profileScreen.email')} value={user?.email} />
        <ProfileItem icon="call-outline" label={t('profileScreen.phone')} value={user?.phone} />
        <ProfileItem icon="id-card-outline" label={t('profileScreen.fullName')} value={user?.full_name} />
      </View>

      {/* App Info */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>{t('profileScreen.application')}</Text>
        <MenuItem icon="language-outline" label={t('profileScreen.language')} value={i18n.language === 'fr' ? t('profileScreen.french') : t('profileScreen.english')} onPress={toggleLanguage} />
        <MenuItem icon="information-circle-outline" label={t('profileScreen.aboutApp')} onPress={() => {
          Alert.alert(
            t('auth.appName'),
            t('profileScreen.aboutText'),
          );
        }} />
        <MenuItem icon="help-circle-outline" label={t('profileScreen.helpSupport')} onPress={() => {
          Alert.alert(t('profileScreen.support'), t('profileScreen.helpText'));
        }} />
      </View>

      {/* Logout */}
      <View style={styles.section}>
        <MenuItem icon="log-out-outline" label={t('profileScreen.logout')} color={COLORS.danger} onPress={handleLogout} />
      </View>

      {/* Footer */}
      <View style={styles.footer}>
        <Image
          source={require('../../assets/dgi-logo.png')}
          style={styles.footerLogo}
          resizeMode="contain"
        />
        <Text style={styles.footerText}>{t('profileScreen.footer')}</Text>
        <Text style={styles.footerVersion}>{t('profileScreen.version')}</Text>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  // Header
  headerCard: {
    backgroundColor: COLORS.primary,
    paddingTop: SPACING.xl,
    paddingBottom: SPACING.lg,
    alignItems: 'center',
    borderBottomLeftRadius: RADIUS.xl,
    borderBottomRightRadius: RADIUS.xl,
    ...SHADOWS.medium,
  },
  avatarContainer: {
    marginBottom: SPACING.md,
  },
  avatar: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: COLORS.white,
    justifyContent: 'center',
    alignItems: 'center',
    ...SHADOWS.medium,
  },
  avatarText: {
    fontSize: 34,
    fontWeight: 'bold',
    color: COLORS.primary,
  },
  userName: {
    fontSize: 22,
    fontWeight: 'bold',
    color: COLORS.white,
    marginBottom: 4,
  },
  userRole: {
    fontSize: 14,
    color: COLORS.primaryMuted,
    marginBottom: SPACING.sm,
  },
  badgeRow: {
    flexDirection: 'row',
  },
  badge: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.white + '20',
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.xs,
    borderRadius: RADIUS.full,
  },
  badgeText: {
    fontSize: 12,
    color: COLORS.white,
    marginLeft: 4,
    fontWeight: '600',
  },
  // Sections
  section: {
    marginTop: SPACING.md,
    marginHorizontal: SPACING.md,
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    overflow: 'hidden',
    ...SHADOWS.small,
  },
  sectionTitle: {
    fontSize: 13,
    fontWeight: '700',
    color: COLORS.textMuted,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    padding: SPACING.md,
    paddingBottom: SPACING.sm,
  },
  // Profile items
  profileItem: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.md,
    borderTopWidth: 1,
    borderTopColor: COLORS.divider,
  },
  profileItemLeft: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  profileItemIcon: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: COLORS.primaryLight,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: SPACING.md,
  },
  profileItemLabel: {
    fontSize: 15,
    color: COLORS.textSecondary,
  },
  profileItemValue: {
    fontSize: 15,
    fontWeight: '500',
    color: COLORS.textPrimary,
    maxWidth: '50%',
    textAlign: 'right',
  },
  // Menu items
  menuItem: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: SPACING.md,
    paddingVertical: SPACING.md,
    borderTopWidth: 1,
    borderTopColor: COLORS.divider,
  },
  menuItemIcon: {
    width: 36,
    height: 36,
    borderRadius: 18,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: SPACING.md,
  },
  menuItemLabel: {
    flex: 1,
    fontSize: 15,
    color: COLORS.textPrimary,
    fontWeight: '500',
  },
  menuItemValue: {
    fontSize: 13,
    color: COLORS.textSecondary,
    marginRight: SPACING.sm,
  },
  // Footer
  footer: {
    alignItems: 'center',
    paddingVertical: SPACING.xl,
    paddingBottom: SPACING.xxl,
  },
  footerLogo: {
    width: 48,
    height: 48,
    marginBottom: SPACING.sm,
  },
  footerText: {
    fontSize: 13,
    color: COLORS.textMuted,
    fontWeight: '500',
  },
  footerVersion: {
    fontSize: 12,
    color: COLORS.textMuted,
    marginTop: 2,
  },
});

export default ProfileScreen;
