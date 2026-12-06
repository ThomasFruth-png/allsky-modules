# Optional Rotate Image WebUI setup

The Allsky Package Manager installs the module and its module assets. The
following extra files are for administrators who also want local help,
additional compass fonts, and browser-based plate solving. Existing flows
and calibration do not need to be removed.

## Local help and compass fonts

From this directory, set `ALLSKY_ROOT` to your Allsky installation. Run these
commands on the Allsky host as a user with administrative access:

```sh
ALLSKY_ROOT="$HOME/allsky"
sudo install -D -m 0644 rotate_image.html "$ALLSKY_ROOT/html/docs/allsky_modules/extra/rotate_image.html"
sudo install -d -m 0755 "$ALLSKY_ROOT/html/allsky/rotator-compass-fonts"
sudo install -m 0644 ../allsky_rotate/compass-fonts/*.ttf "$ALLSKY_ROOT/html/allsky/rotator-compass-fonts/"
```

Install these files from the same branch as the module.

## Browser plate solving

The public helper uses the existing **Allsky WebUI login** and request
validation. It does not ship a host- or network-specific login exception.
It requires a compatible Meteor Detection (temporal) package containing
Benjamin Hartwich's `calibrate_fisheye.py` and its solver dependencies.
Meteor Detection does not have to be active in the capture flow.

For a standard Raspberry Pi installation running the WebUI as `www-data`:

```sh
sudo install -d -o root -g root -m 0755 "$ALLSKY_ROOT/.rotator-calibration-code"
sudo install -d -o www-data -g www-data -m 0700 "$ALLSKY_ROOT/.rotator-calibration-stage"
sudo install -m 0644 rotator-calibrate.py "$ALLSKY_ROOT/.rotator-calibration-code/rotator-calibrate.py"
sudo install -m 0644 rotator-calibration.php "$ALLSKY_ROOT/html/includes/rotator-calibration.php"
```

Enable Allsky WebUI login and open **Rotate Image → Live Preview →
Set Up North Alignment…**. Select a clear, unrotated camera frame without
a mask, border or overlay. Review the solve before saving. Without browser
calibration you can still use an existing compatible calibration or Manual
Rotation. No calibration data or demo photos are included.