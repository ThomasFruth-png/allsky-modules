# Rotate Image

An interactive image rotation and orientation module for Allsky.

**Version:** v1.0.0-dev.1
**Author:** ThomasFruth-png
**Status:** Development / Pre-release

## Features

- Interactive image rotation with live preview.
- Manual rotation with fine angle adjustment.
- Optional fisheye-calibrated rotation around the optical center.
- Circular image masking with adjustable diameter and position.
- Configurable compass overlay.
- Automatic camera resolution detection.
- Camera presets and custom resolutions.
- Four selectable interpolation methods.
- Independent daytime and nighttime settings.
- Settings import between enabled flows.
- RAM-based processing performance statistics.
- Native Allsky light and dark mode support.
- Support for 8-bit and 16-bit images.

## Installation

This module is currently a development pre-release intended
for testing before inclusion in the official Allsky module
repository.

## Usage

Add Rotate Image to the daytime or nighttime processing flow.

Place the module before the standard Allsky overlay if the
overlay should remain upright.

The module provides four configuration tabs:

- Live Preview
- Camera Settings
- Image Processing
- Flow Settings

Daytime and nighttime configurations are stored independently.

Imported settings are not saved until the user confirms
the changes using the standard Allsky Save button.

## Fisheye Calibration

Calibrated rotation uses an existing fisheye calibration file.

The module validates the calibration against the current
image dimensions and rotates around the optical center.

If calibration is unavailable or invalid, the module falls
back to manual rotation.

Rotation does not correct image mirroring.

## Module Integration

The following environment variables are published after
successful image processing:

- AS_ROTATEANGLE: Applied counter-clockwise rotation in degrees.
- AS_ROTATECX: Horizontal rotation center in pixels.
- AS_ROTATECY: Vertical rotation center in pixels.

Downstream calibration-dependent modules must account for
the applied rotation.

## Performance

Processing statistics are maintained in RAM to avoid
unnecessary persistent storage writes.

The module reports the latest, average, minimum and maximum
processing times using a rolling history of up to 30 samples.

## Dependencies

The module uses Python, NumPy and OpenCV provided by
the existing Allsky environment.

No additional dependencies are currently required.

## Testing

Development testing includes an automated regression suite
covering 84 test groups, including:

- Image rotation and interpolation.
- Circular masking.
- Compass rendering.
- 8-bit and 16-bit image handling.
- Fisheye calibration validation.
- Preview and geometry generation.
- Performance statistics.
- Module cleanup.

Additional real-camera testing and official Module Manager
installation testing are pending.

## Known Limitations

- Output image dimensions remain unchanged during rotation.
- Image corners may be cropped at arbitrary rotation angles.
- Rotation cannot correct mirrored images.
- Calibration-dependent downstream modules require
  compatible coordinate transformation support.

## AI Assistance

AI assistance was used while preparing this contribution.
The generated code and documentation were reviewed and
tested during development.

## Feedback

Feedback and additional camera compatibility testing
are welcome.

Discussion:
https://github.com/AllskyTeam/allsky/discussions/5706
