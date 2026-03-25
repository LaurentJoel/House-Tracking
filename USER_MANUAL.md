# User Manual - House Tracking Mobile App
## Internal Revenue Services of Cameroon

## Table of Contents
1. [Introduction](#introduction)
2. [Getting Started](#getting-started)
3. [Login and Authentication](#login-and-authentication)
4. [GPS Check-In Process](#gps-check-in-process)
5. [Property Data Entry](#property-data-entry)
6. [Photo Capture](#photo-capture)
7. [Offline Mode](#offline-mode)
8. [Troubleshooting](#troubleshooting)
9. [Best Practices](#best-practices)

---

## Introduction

Welcome to the House Tracking mobile application for the Internal Revenue Services of Cameroon. This app enables field agents to:

- **Locate properties** using GPS and OSM polygon matching
- **Collect property information** including owner details and building characteristics
- **Capture photos** for building assessment
- **Work offline** in areas with poor connectivity
- **Sync data** automatically when connection is available

### System Requirements

- Android 6.0+ or iOS 12.0+
- GPS-enabled device
- Camera (for photo capture)
- Minimum 2GB RAM
- 500MB free storage
- Internet connection (for initial setup and sync)

---

## Getting Started

### Installation

1. **Download the app** from your organization's distribution channel
2. **Install** the application on your device
3. **Open** the app and grant necessary permissions:
   - Location/GPS access
   - Camera access
   - Photo library access
   - Storage access

### First-Time Setup

1. Enter your **username** and **password** provided by your administrator
2. Complete the **login** process
3. The app will automatically check for GPS signal
4. You're now ready to start property tracking

---

## Login and Authentication

### Logging In

1. Open the app
2. Enter your **username** in the first field
3. Enter your **password** in the second field
4. Tap the **Login** button

### If You Forget Your Password

Contact your system administrator to reset your credentials.

### Session Management

- Your session remains active for 24 hours
- The app automatically refreshes your authentication
- You'll be logged out if inactive for extended periods

---

## GPS Check-In Process

### Step 1: Navigate to Property Location

1. From the main screen, tap **GPS Check-In**
2. The app will request GPS access if not already granted
3. Navigate to the property you need to assess

### Step 2: Activate GPS

1. Tap **Get GPS Signal** button
2. Wait for GPS to acquire satellite signal
3. Check the **GPS Accuracy** indicator:
   - **Green** (< 10m): Excellent accuracy
   - **Yellow** (10-20m): Good accuracy
   - **Red** (> 20m): Poor accuracy, try to improve

### Improving GPS Accuracy

- Move to an **open area** away from tall buildings
- Wait 30-60 seconds for signal to stabilize
- Ensure **clear view of sky**
- Avoid **indoor locations**

### Step 3: Polygon Matching

The app will automatically:

1. **Search** for OSM polygons at your location
2. **Match** your GPS position with house polygons
3. **Display** the immatriculation number if found

### If No Polygon is Found

The app will show **nearby polygons** within 50 meters:

1. Review the list of nearby properties
2. Tap on the correct property
3. Verify the immatriculation number
4. Proceed to data entry

### If Still No Match

1. Verify you're at the correct location
2. Check GPS accuracy
3. Try moving slightly closer to the property
4. Contact supervisor if issue persists

---

## Property Data Entry

### Owner Information (Required)

1. **Owner Name**: Enter full legal name
2. **Owner Phone**: Enter contact number
3. **Owner Sex**: Select from dropdown (Male/Female/Other)

### Address Details (Required)

1. **Full Address**: Complete street address
2. **City**: City or town name
3. **Region**: Administrative region

### Building Characteristics

1. **Building Type**: Select one:
   - **Residential**: Houses, apartments
   - **Commercial**: Shops, offices
   - **Mixed**: Both residential and commercial

2. **Storey Building**: Check if building has multiple floors
   - Tap the checkbox to enable/disable

3. **Floor Count**: Number of floors (1-10)

4. **Room Count**: Total number of rooms

5. **Construction Material**: Describe materials used
   - Examples: "Concrete", "Brick", "Wood", "Metal"

6. **Estimated Area**: Enter area in square meters
   - Use visual estimation or measurements

### Verification Notes

Add any additional observations:
- Property condition
- Special features
- Access issues
- Owner availability
- Any other relevant information

---

## Photo Capture

### Photo Requirements

**Two photos are mandatory**:

1. **Front Photo**: Main facade of the building
2. **Side Photo**: Side view to assess building structure

### Taking Photos

#### For Front Photo:

1. Tap **Add Front** button
2. Choose option:
   - **Take Photo**: Capture new photo
   - **Choose from Library**: Select existing photo
3. Position camera to show:
   - Full front facade
   - Main entrance
   - Building height
   - Surrounding context
4. Capture the photo
5. Review and confirm

#### For Side Photo:

1. Tap **Add Side** button
2. Choose option:
   - **Take Photo**: Capture new photo
   - **Choose from Library**: Select existing photo
3. Position camera to show:
   - Side elevation
   - Number of floors clearly visible
   - Building depth
   - Roof structure
4. Capture the photo
5. Review and confirm

### Photo Quality Guidelines

- **Clear and focused**: Ensure photos are not blurry
- **Good lighting**: Take photos in daylight
- **Proper angle**: Show the building clearly
- **No obstructions**: Avoid trees, vehicles blocking view
- **Recent**: Photos should be current

### Photo Tips for Storey Buildings

For side photos of multi-story buildings:

- Capture from ground level looking up
- Show all floors clearly
- Include roof structure
- Show windows on each floor
- Avoid extreme angles

---

## Offline Mode

### Working Offline

The app supports offline data collection:

1. **GPS Tracking**: Continues to work offline
2. **Data Entry**: Save property information locally
3. **Photo Capture**: Store photos on device
4. **Automatic Sync**: Uploads when connection restored

### Offline Indicators

- **Orange icon** in header: Offline mode active
- **Sync pending** counter: Shows unsynced items
- **Saved locally** message: Data stored on device

### Syncing Data

When internet connection is restored:

1. App automatically detects connection
2. Begins syncing in background
3. Shows **Syncing...** status
4. Displays **Sync complete** when finished

### Manual Sync

To manually trigger sync:

1. Ensure you have internet connection
2. Pull down on main screen
3. Wait for sync to complete

### Offline Data Storage

- Properties: Saved in device storage
- Photos: Cached temporarily
- GPS logs: Stored locally
- **Note**: Regularly sync to prevent data loss

---

## Troubleshooting

### GPS Issues

#### Problem: GPS not working

**Solutions**:
1. Check device GPS is enabled
2. Grant location permission to app
3. Move to open area
4. Restart the app
5. Restart the device

#### Problem: Poor GPS accuracy (> 20m)

**Solutions**:
1. Wait longer for signal to stabilize
2. Move away from tall buildings
3. Go outdoors with clear sky view
4. Avoid valleys or canyons
5. Check device GPS calibration

### Connection Issues

#### Problem: Cannot connect to server

**Solutions**:
1. Check internet connection
2. Verify API server is running
3. Check firewall settings
4. Contact administrator

#### Problem: Login fails

**Solutions**:
1. Verify username and password
2. Check internet connection
3. Contact administrator for password reset

### Photo Issues

#### Problem: Cannot take photos

**Solutions**:
1. Grant camera permission
2. Check camera is not in use by another app
3. Clear camera app cache
4. Restart the app

#### Problem: Photo upload fails

**Solutions**:
1. Check internet connection
2. Reduce photo quality
3. Try uploading one photo at a time
4. Check available storage space

### Polygon Matching Issues

#### Problem: No polygon found

**Solutions**:
1. Verify GPS accuracy
2. Move closer to property
3. Check nearby polygons list
4. Verify property exists in OSM database
5. Contact supervisor

#### Problem: Wrong polygon matched

**Solutions**:
1. Review nearby polygons list
2. Select correct property manually
3. Verify immatriculation number
4. Add verification notes about discrepancy

### App Performance

#### Problem: App runs slowly

**Solutions**:
1. Close other running apps
2. Clear app cache
3. Restart the device
4. Check available storage space
5. Update app to latest version

#### Problem: App crashes

**Solutions**:
1. Restart the app
2. Clear app cache
3. Update to latest version
4. Reinstall the app
5. Contact technical support

---

## Best Practices

### Daily Workflow

1. **Morning**: Check internet connection and sync any offline data
2. **Field Work**: 
   - Arrive at property location
   - Activate GPS and wait for good signal
   - Match polygon and verify immatriculation
   - Enter property data
   - Capture required photos
   - Save and confirm
3. **Evening**: Sync all collected data to server

### Data Quality

- **Verify** GPS accuracy before proceeding
- **Double-check** immatriculation numbers
- **Complete** all required fields
- **Take clear** photos from proper angles
- **Add notes** for any unusual situations

### Battery Management

- **Close** unused apps
- **Reduce** screen brightness
- **Enable** power saving mode
- **Sync** regularly to clear offline data
- **Carry** power bank for field work

### Data Safety

- **Sync daily** to prevent data loss
- **Don't delete** app without syncing
- **Backup** important data
- **Report** any data discrepancies immediately

### Communication

- **Report** technical issues to supervisor
- **Document** any problems encountered
- **Share** best practices with team
- **Provide feedback** for app improvements

---

## Quick Reference

### Required Fields

- ✓ Owner Name
- ✓ Owner Phone
- ✓ Address
- ✓ Front Photo
- ✓ Side Photo

### GPS Accuracy Guidelines

- **< 10m**: Excellent - Proceed
- **10-20m**: Good - Acceptable
- **> 20m**: Poor - Try to improve

### Photo Checklist

- [ ] Front view shows main facade
- [ ] Side view shows building height
- [ ] Photos are clear and focused
- [ ] Good lighting conditions
- [ ] No obstructions blocking view

### Sync Status

- **Green check**: All data synced
- **Orange cloud**: Offline data pending
- **Blue arrow**: Syncing in progress

---

## Support

### Technical Support

- **Email**: support@irscameroon.gov.cm
- **Phone**: [Support phone number]
- **Hours**: Monday-Friday, 8:00 AM - 5:00 PM

### Emergency Contact

For critical issues affecting field operations:
- **Contact**: [Emergency contact]
- **Available**: 24/7

### Reporting Issues

When reporting problems, include:

1. **Device model** and OS version
2. **App version** (in settings)
3. **Error message** (screenshot if possible)
4. **Steps to reproduce** the issue
5. **GPS coordinates** where issue occurred

---

## Appendix

### Glossary

- **Polygon**: Geographic boundary of a property from OSM
- **Immatriculation**: Unique property identification number
- **GPS**: Global Positioning System
- **OSM**: OpenStreetMap
- **Sync**: Transfer data between device and server

### Keyboard Shortcuts

- **Back button**: Return to previous screen
- **Pull down**: Trigger manual sync
- **Long press**: View options menu

### App Versions

- **Current**: 1.0.0
- **Minimum required**: 1.0.0
- **Update frequency**: Monthly

---

**Document Version**: 1.0  
**Last Updated**: March 2026  
**Classification**: Internal Use - IRS Cameroon
