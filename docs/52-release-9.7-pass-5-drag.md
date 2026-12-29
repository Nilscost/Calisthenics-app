# 52 · Release 9.7 pass 5: drag in the preview must work with a real finger

Same rules as docs/48 (this clone and branch only, never push, no changes to clips, thumbs or tools/blender, no owner data in the repo). Bug fix only. Failing test first.

## P5-01 Auto-scroll uses the wrong coordinates
`PreviewGestures.kt`, `DragReorderController.handleDragDelta(... pointerWindowY)` is called with `change.position.y`. That is the position INSIDE the card, not in the window or the scroll viewport.
It is nearly always smaller than `viewportHeightPx * 0.14f`, so the list scrolls up on almost every drag event, whatever the direction.
- Use the finger position relative to the visible scroll viewport (for example `LayoutCoordinates` of the card and of the viewport, or root coordinates for both). Check that `reportViewportHeight` is really called
  with the viewport's height, not the content height, at all call sites (`PreviewScreen.kt`, `ProgramPreview.kt`).
- Auto-scroll only near the top or bottom edge, only in that direction, and keep going while the finger rests at the edge (a pointer that does not move sends no events).
- While the list scrolls under the finger, the card must stay under the finger: include the scrolled distance in the offset and in the swap decision.
- Use the real height of the neighbour being passed (cards differ in height; break rows sit between them), not only the dragged card's own height.
- After a reorder the composable may be re-keyed: make sure the running gesture survives several swaps in one drag.

## P5-02 Tests with real touch input
The current tests call the semantics action `OnLongClick`; no test moves a finger. Add Robolectric Compose tests with `performTouchInput` (down, advance the main clock past the long-press timeout, moveBy, up):
1. Hold: overlay opens with the right exercise's name; it is still open while the finger stays down; it closes on release; order unchanged.
2. Hold, then drag down past two cards: overlay closes, order changes by two, the started plan has that order.
3. Drag up, the same.
4. Grip handle: drags at once without the hold.
5. Quick swipe on a card: the page scrolls, nothing is reordered, no overlay.
6. Drag in the middle of the screen: scroll position does NOT change (this is the failing test for P5-01).
7. Drag held at the bottom edge: the list scrolls down and continues; the same at the top edge.
8. Pairs format: after a drag the partners follow the new visible order.
9. The same hold and drag checks for `ProgramPreview`.
Also rename `longPressRemovesAnExerciseAfterConfirmationAndUndoRestoresIt`; it no longer describes what happens.

## P5-03 Finish
ONE full run of domain, data and app tests on the FINAL commit (pass 4 only re-ran two app classes on its final commit), content validation, string check. If `ProgressScreenTest` times out under load, find out why
(raise the test's own timeout only if the screen is really just slow here, and say so). Update STATUS.md. Write `work/REPORT5.md`: commits, real test counts, not done, risks. Never claim a phone test.
