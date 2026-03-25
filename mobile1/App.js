import './src/i18n';
import React from 'react';
import { View, ActivityIndicator, StyleSheet } from 'react-native';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { Ionicons } from '@expo/vector-icons';
import { useTranslation } from 'react-i18next';
import { AuthProvider, useAuth } from './src/context/AuthContext';
import { COLORS } from './src/theme/colors';

import LoginScreen from './src/screens/LoginScreen';
import RegisterScreen from './src/screens/RegisterScreen';
import DashboardScreen from './src/screens/DashboardScreen';
import GPSCheckInScreen from './src/screens/GPSCheckInScreen';
import PropertyFormScreen from './src/screens/PropertyFormScreen';
import PropertiesListScreen from './src/screens/PropertiesListScreen';
import ProfileScreen from './src/screens/ProfileScreen';

const Stack = createStackNavigator();
const Tab = createBottomTabNavigator();

const stackScreenOptions = {
  headerStyle: { backgroundColor: COLORS.primary, elevation: 4, shadowOpacity: 0.15 },
  headerTintColor: COLORS.white,
  headerTitleStyle: { fontWeight: '700', fontSize: 18 },
};

// Auth stack — Login + Register
const AuthStack = () => (
  <Stack.Navigator screenOptions={{ ...stackScreenOptions, headerShown: false }}>
    <Stack.Screen name="Login" component={LoginScreen} />
    <Stack.Screen name="Register" component={RegisterScreen} />
  </Stack.Navigator>
);

// GPS Check-In tab stack
const GPSStack = () => {
  const { t } = useTranslation();
  return (
    <Stack.Navigator screenOptions={stackScreenOptions}>
      <Stack.Screen name="GPSCheckIn" component={GPSCheckInScreen} options={{ title: t('nav.gpsCheckIn') }} />
      <Stack.Screen name="PropertyForm" component={PropertyFormScreen} options={{ title: t('nav.propertyForm') }} />
    </Stack.Navigator>
  );
};

// Properties tab stack
const PropertiesStack = () => {
  const { t } = useTranslation();
  return (
    <Stack.Navigator screenOptions={stackScreenOptions}>
      <Stack.Screen name="PropertiesList" component={PropertiesListScreen} options={{ title: t('nav.properties') }} />
    </Stack.Navigator>
  );
};

// Profile tab stack
const ProfileStack = () => {
  const { t } = useTranslation();
  return (
    <Stack.Navigator screenOptions={stackScreenOptions}>
      <Stack.Screen name="Profile" component={ProfileScreen} options={{ title: t('nav.myProfile') }} />
    </Stack.Navigator>
  );
};

// Main bottom tab navigator
const MainTabs = () => {
  const { t } = useTranslation();
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarIcon: ({ focused, color, size }) => {
          let iconName;
          switch (route.name) {
            case 'DashboardTab': iconName = focused ? 'grid' : 'grid-outline'; break;
            case 'GPSCheckInTab': iconName = focused ? 'location' : 'location-outline'; break;
            case 'PropertiesTab': iconName = focused ? 'home' : 'home-outline'; break;
            case 'ProfileTab': iconName = focused ? 'person' : 'person-outline'; break;
            default: iconName = 'ellipse';
          }
          return <Ionicons name={iconName} size={size} color={color} />;
        },
        tabBarActiveTintColor: COLORS.primary,
        tabBarInactiveTintColor: COLORS.textMuted,
        tabBarStyle: {
          backgroundColor: COLORS.white,
          borderTopColor: COLORS.border,
          borderTopWidth: 1,
          height: 60,
          paddingBottom: 8,
          paddingTop: 4,
          elevation: 8,
          shadowColor: COLORS.shadow,
          shadowOffset: { width: 0, height: -2 },
          shadowOpacity: 0.1,
          shadowRadius: 4,
        },
        tabBarLabelStyle: { fontSize: 11, fontWeight: '600' },
      })}
    >
      <Tab.Screen name="DashboardTab" component={DashboardScreen} options={{ title: t('nav.dashboard'), headerShown: true, headerStyle: stackScreenOptions.headerStyle, headerTintColor: COLORS.white, headerTitleStyle: stackScreenOptions.headerTitleStyle }} />
      <Tab.Screen name="GPSCheckInTab" component={GPSStack} options={{ title: t('nav.checkIn') }} />
      <Tab.Screen name="PropertiesTab" component={PropertiesStack} options={{ title: t('nav.properties') }} />
      <Tab.Screen name="ProfileTab" component={ProfileStack} options={{ title: t('nav.profile') }} />
    </Tab.Navigator>
  );
};

const AppNavigator = () => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={COLORS.primary} />
      </View>
    );
  }

  return (
    <NavigationContainer>
      {user ? <MainTabs /> : <AuthStack />}
    </NavigationContainer>
  );
};

const App = () => (
  <AuthProvider>
    <AppNavigator />
  </AuthProvider>
);

const styles = StyleSheet.create({
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: COLORS.background,
  },
});

export default App;
