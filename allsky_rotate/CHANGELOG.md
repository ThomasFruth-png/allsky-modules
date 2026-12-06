# Rotate Image changelog

## v1.0.0-dev.5

- Keeps the Variables table inside the settings dialog and wraps descriptions on narrow screens.

- Installs the English User Guide automatically so the existing Help button works on a clean installation. Restores the native documentation search and light/dark toggle, and adds a search for sections within the Rotate Image guide.

- Installs the archive helper through the Package Manager. Photos and previews are independent of Ben’s solver. Find North explains missing requirements. Direct local calibration works without credentials when Allsky login is off.
- Detect Image Circle enables the mask in the editor draft and restores the previous state if the proposal fails or is discarded.

## v1.0.0-dev.4

- Fixed the settings dialog layout at narrow widths and browser zoom levels. Live Preview and Rotation stack when space is limited and align side by side on wider screens. The North Alignment dialog reserves space for the photo while it loads, so the window no longer jumps.
- Added the North Alignment wizard with archive photo preview, actual capture dates across midnight, and integrated fisheye plate solving. Successful solves are saved only after confirmation. A successful real solve selects North Up in the current draft. Saving the new calibration or choosing Keep Current Calibration preserves that selection; cancelling with Esc restores the previous mode.
- Added Calibration History with dated entries, restore confirmation and deduplicated backups.
- Added Detect Image Circle with a +5 px default edge margin, a red preview outline on success, adjustable offsets and a separate Use Suggested Mask step. The outline starts off and turns on when the diameter is changed manually. Preview Mask starts on when Circular Mask is enabled and can be toggled for comparison. Detect Image Circle enables the mask in the draft and restores its previous state if detection fails or the suggestion is discarded.
- Added configurable mask colour and support for matching it in compatible Add Border to Image versions.
- Kept the compass as a multilingual preview guide only. Removed saved compass rendering, turned preview guides off when reopening the dialog, and clarified that Show Outline never appears in saved images.
- Processing Performance now follows the active Daytime or Nighttime capture by default, with manual selection still available for comparison.
- Marked calibrated centering as Advanced. It remains off by default. Added a compatibility warning for downstream modules that do not account for AS_ROTATETX and AS_ROTATETY.
- Updated the English user guide for the new layout, archive calibration, circular mask and performance controls. Documented the stable photo area during loading, the Day/Night import save steps, and the difference between native Extra Data and current-frame variables.
