**All 3 QA trials failed. Hold the release.**

**B. Cancel exposes an unsaved title on another device.** Start with “Blue”. Type “River” and select Cancel. A second device shows “River”. It should show “Blue”. Keep edits local until Save. Repeat the test and verify that both devices show “Blue” after reload.

**C. Keyboard users cannot save.** Press Enter to open Rename. Type “Snow”. Tab moves from Title to Cancel and back to Title. Enter in Title adds a line. Only a pointer activates Save. Make Save reachable with Tab and operable with Enter and Space. Test each key separately. Verify that “Snow” remains after reload.

**A. A late reply replaces the latest title in the list.** Save “Lake”, then immediately save “Forest”. The server commits both in that order. Replies arrive in reverse order. The list shows “Lake” until reload. Ignore replies for older saved versions. Repeat with both reply orders. Verify that both devices show “Forest” without a reload.
