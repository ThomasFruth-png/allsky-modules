# Rotate Image WebUI notes

The Allsky Package Manager installs the archive and calibration bridge. The
archive uses Allsky's normal captures; no custom gallery or hour filter is
required. Photos and previews work even without the solver. Browser plate
solving, saving and restoring work directly on the same local network
when Allsky login is disabled. If Allsky login is already enabled, its
existing protection stays in effect. Do not expose a login-disabled
WebUI through port forwarding or a public reverse proxy. Find North
needs Benjamin Hartwich's compatible Meteor Detection
(temporal) solver and its dependencies. The meteor module does not have
to be active in the capture flow. No demo photos are included.

The Package Manager also installs the [User Guide](../allsky_rotate/docs/rotate_image.html).
Open it with the module’s existing Help button.

The optional additional preview compass fonts and their licenses are included
with the module. Place the font files in `html/allsky/rotator-compass-fonts`
if you need those custom glyphs in your browser.
