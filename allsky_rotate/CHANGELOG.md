# Rotate Image changelog

## v1.0.0-dev.5.1

- Store the preview JPEG in module data/images, and temporary JSON geometry and performance summaries under ALLSKY_TMP/rotate-image. Serve them through a bounded WebUI helper without Website symlinks. Clean up dev.5 generated Website files on installation. No changes to image processing or calibration behavior.

## v1.0.0-dev.5

- Kept the settings layout steady when switching between Manual Rotation and North Up. Fisheye calibration details appear only when using North Up.
- Let the Live Preview and North Alignment footer scroll normally so they do not cover controls.
- Grouped the five Rotate Image exports in the Variables tab and added their latest processed values, copy buttons and a refresh hint. The exports themselves are unchanged.

- Added English video guides for North Up, Circular Mask and Flow Settings Import to the User Guide, with Watch guide buttons in the corresponding Rotate Image panels.
- Added deletion of individual inactive calibration backups and a temporary Manual 0° preview while setting up North Alignment.
- Added an optional Package Manager shortcut when the Meteor Detection solver is missing.
- Clarified when automatic camera detection refreshes.
- Made the North Alignment result more compact, with a green North found status, visible confirmation buttons, a Change photo action, and clearer instructions for saving North Up.

- Live Preview shows when the displayed picture was last updated. Before a picture is available, the preview shows Waiting for picture.

- Added an Archive filter that uses the configured JPEG or PNG filename in Auto. Search for part of a different name without typing the extension. No matches preserve the current photo selection; Use Auto resets the filter.
- Made Archive filter a visible button with an Auto or Custom indicator. Opening it does not resize the calibration dialog or shift the photo preview.
- Added Choose photo from PC for JPEG or PNG files up to 16 MB. The original capture time is taken from the filename when recognised or entered in Pi local time. Photos are sent only on Find North and are not added to the archive. Dismissing the file picker leaves calibration setup open.
- Kept the pending Circular Mask fill aligned with its red outline when switching between Manual Rotation and North Up. Center Mask and manual offsets dismiss the pending proposal.
- Updated the English guide with archive search, PC photo requirements and the unchanged save-confirmation workflow.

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
