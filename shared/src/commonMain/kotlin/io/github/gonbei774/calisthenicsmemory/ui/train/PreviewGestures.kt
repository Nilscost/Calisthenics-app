package io.github.gonbei774.calisthenicsmemory.ui.train

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.scrollBy
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChange
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.LocalViewConfiguration
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.CustomAccessibilityAction
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.customActions
import androidx.compose.ui.semantics.onLongClick
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.zIndex
import app.calisthenics.domain.model.ExerciseVariation
import io.github.gonbei774.calisthenicsmemory.platform.currentPlatformContext
import io.github.gonbei774.calisthenicsmemory.shared.resources.*
import io.github.gonbei774.calisthenicsmemory.ui.icons.Icons
import io.github.gonbei774.calisthenicsmemory.ui.icons.filled.Close
import io.github.gonbei774.calisthenicsmemory.ui.screens.DemoClips
import io.github.gonbei774.calisthenicsmemory.ui.screens.DemoPlayer
import io.github.gonbei774.calisthenicsmemory.ui.theme.Spacing
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull
import org.jetbrains.compose.resources.stringResource
import kotlin.math.abs

/** 6-dot drag grip handle (no external icon needed; works cleanly on Android and Web). */
@Composable
fun GripHandle(modifier: Modifier = Modifier) {
    val dotColor = MaterialTheme.colorScheme.outline
    val label = stringResource(Res.string.preview_drag_reorder)
    Box(
        modifier.size(width = 32.dp, height = Spacing.touch)
            .semantics { contentDescription = label },
        contentAlignment = Alignment.Center,
    ) {
        Canvas(Modifier.size(width = 12.dp, height = 20.dp)) {
            val r = 2.dp.toPx()
            val xs = listOf(size.width * 0.25f, size.width * 0.75f)
            val ys = listOf(size.height * 0.18f, size.height * 0.50f, size.height * 0.82f)
            for (y in ys) for (x in xs) {
                drawCircle(dotColor, radius = r, center = Offset(x, y))
            }
        }
    }
}

/** Floating demo video card shown at the top while holding a Preview card (or via TalkBack "Show video"). */
@Composable
fun PreviewVideoOverlay(variation: ExerciseVariation?, onDismiss: () -> Unit, modifier: Modifier = Modifier) {
    if (variation == null) return
    val ctx = currentPlatformContext()
    Surface(
        modifier = modifier
            .fillMaxWidth()
            .padding(horizontal = Spacing.l, vertical = Spacing.s)
            .zIndex(20f)
            .testTag("preview_video_overlay"),
        shape = MaterialTheme.shapes.large,
        tonalElevation = 8.dp,
        shadowElevation = 8.dp,
    ) {
        Column(Modifier.padding(Spacing.m), verticalArrangement = Arrangement.spacedBy(Spacing.s)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(variation.name, style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f).testTag("preview_video_title"))
                IconButton(onClick = onDismiss, modifier = Modifier.size(36.dp).testTag("preview_video_close")) {
                    Icon(Icons.Filled.Close, stringResource(Res.string.preview_video_close))
                }
            }
            Box(
                Modifier.fillMaxWidth().height(200.dp).clip(RoundedCornerShape(12.dp)).background(Color.White),
                contentAlignment = Alignment.Center,
            ) {
                if (variation.demonstrationHold) {
                    Text(
                        variation.instructions.joinToString(" ").ifBlank { stringResource(Res.string.progress_teaching_hold) },
                        Modifier.padding(Spacing.m),
                        style = MaterialTheme.typography.bodyMedium,
                        color = Color.Black,
                    )
                } else {
                    val clip = remember(variation.id) { DemoClips.file(ctx, variation.id) }
                    if (clip != null) DemoPlayer(clip, controls = false, fit = true, minHeight = 180.dp)
                    else Text(variation.instructions.firstOrNull().orEmpty(), Modifier.padding(Spacing.m), style = MaterialTheme.typography.bodyMedium, color = Color.Black)
                }
            }
        }
    }
}

/** Tracks vertical drag reordering state and auto-scrolls the parent [scrollState] while dragging. */
class DragReorderController(
    private val scrollState: ScrollState,
    private val scope: CoroutineScope,
) {
    var draggingKey by mutableStateOf<String?>(null)
    var dragOffsetY by mutableFloatStateOf(0f)
    private val heights = mutableMapOf<String, Int>()
    private var viewportHeightPx = 1200

    fun reportViewportHeight(px: Int) {
        if (px > 0) viewportHeightPx = px
    }

    fun reportItemHeight(key: String, px: Int) {
        if (px > 0) heights[key] = px
    }

    fun dragModifier(key: String, index: Int, count: Int, onMove: (Int, Int) -> Unit): Modifier {
        val active = draggingKey == key
        return this.let {
            Modifier
                .onGloballyPositioned { reportItemHeight(key, it.size.height) }
                .zIndex(if (active) 10f else 0f)
                .graphicsLayer {
                    translationY = if (active) dragOffsetY else 0f
                    shadowElevation = if (active) 12f else 0f
                }
        }
    }

    private fun handleDragDelta(
        key: String,
        currentIndexRef: State<Int>,
        countRef: State<Int>,
        dy: Float,
        onMoveRef: State<(Int, Int) -> Unit>,
        pointerWindowY: Float,
    ) {
        dragOffsetY += dy
        val cur = currentIndexRef.value
        val total = countRef.value
        val h = (heights[key] ?: 160).toFloat()
        val threshold = h * 0.55f
        if (dragOffsetY > threshold && cur < total - 1) {
            onMoveRef.value(cur, cur + 1)
            dragOffsetY -= h
        } else if (dragOffsetY < -threshold && cur > 0) {
            onMoveRef.value(cur, cur - 1)
            dragOffsetY += h
        }
        val edge = viewportHeightPx * 0.14f
        if (pointerWindowY < edge) {
            scope.launch { scrollState.scrollBy(-18f) }
        } else if (pointerWindowY > viewportHeightPx - edge) {
            scope.launch { scrollState.scrollBy(18f) }
        }
    }

    fun finishDrag() {
        draggingKey = null
        dragOffsetY = 0f
    }

    /**
     * Long-press shows the video overlay while held down; moving past touchSlop AFTER long-press
     * closes the video and drags the card. Moving BEFORE long-press cancels so page scroll is never stolen.
     */
    @Composable
    fun holdToPreviewOrDragModifier(
        key: String,
        index: Int,
        count: Int,
        onPreviewStart: () -> Unit,
        onPreviewEnd: () -> Unit,
        onMove: (Int, Int) -> Unit,
    ): Modifier {
        val viewConfig = LocalViewConfiguration.current
        val haptic = LocalHapticFeedback.current
        val indexRef = rememberUpdatedState(index)
        val countRef = rememberUpdatedState(count)
        val moveRef = rememberUpdatedState(onMove)
        val startRef = rememberUpdatedState(onPreviewStart)
        val endRef = rememberUpdatedState(onPreviewEnd)
        return Modifier.pointerInput(key) {
            awaitEachGesture {
                val down = awaitFirstDown(requireUnconsumed = false)
                val slop = viewConfig.touchSlop
                var totalMove = 0f
                val longPressed = withTimeoutOrNull(viewConfig.longPressTimeoutMillis) {
                    while (true) {
                        val event = awaitPointerEvent()
                        val change = event.changes.firstOrNull { it.id == down.id } ?: return@withTimeoutOrNull false
                        if (!change.pressed) return@withTimeoutOrNull false
                        val d = change.positionChange()
                        totalMove += abs(d.x) + abs(d.y)
                        if (totalMove > slop) return@withTimeoutOrNull false
                    }
                    @Suppress("UNREACHABLE_CODE")
                    false
                }
                if (longPressed == false) return@awaitEachGesture // moved before timeout or released -> let page scroll
                haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                startRef.value()
                var dragging = false
                var dragAccum = 0f
                try {
                    while (true) {
                        val event = awaitPointerEvent()
                        val change = event.changes.firstOrNull { it.id == down.id } ?: break
                        if (!change.pressed) break
                        val dy = change.positionChange().y
                        if (!dragging) {
                            dragAccum += abs(dy)
                            if (dragAccum > slop) {
                                dragging = true
                                endRef.value()
                                draggingKey = key
                                dragOffsetY = 0f
                                change.consume()
                                handleDragDelta(key, indexRef, countRef, dy, moveRef, change.position.y)
                            }
                        } else {
                            change.consume()
                            handleDragDelta(key, indexRef, countRef, dy, moveRef, change.position.y)
                        }
                    }
                } finally {
                    endRef.value()
                    if (dragging) finishDrag()
                }
            }
        }
    }

    /** Immediate vertical drag modifier for the grip handle (works with both mouse and touch). */
    @Composable
    fun gripDragModifier(
        key: String,
        index: Int,
        count: Int,
        onMove: (Int, Int) -> Unit,
    ): Modifier {
        val haptic = LocalHapticFeedback.current
        val indexRef = rememberUpdatedState(index)
        val countRef = rememberUpdatedState(count)
        val moveRef = rememberUpdatedState(onMove)
        return Modifier.pointerInput(key) {
            awaitEachGesture {
                val down = awaitFirstDown(requireUnconsumed = false)
                down.consume()
                haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                draggingKey = key
                dragOffsetY = 0f
                try {
                    while (true) {
                        val event = awaitPointerEvent()
                        val change = event.changes.firstOrNull { it.id == down.id } ?: break
                        if (!change.pressed) break
                        val dy = change.positionChange().y
                        change.consume()
                        handleDragDelta(key, indexRef, countRef, dy, moveRef, change.position.y)
                    }
                } finally {
                    finishDrag()
                }
            }
        }
    }
}

/** TalkBack / accessibility actions required by D7: Move up / Move down / Remove / Show video. */
@Composable
fun Modifier.previewCardSemantics(
    index: Int,
    count: Int,
    onMoveUp: () -> Unit,
    onMoveDown: () -> Unit,
    onRemove: () -> Unit,
    onShowVideo: () -> Unit,
): Modifier {
    val moveUpLabel = stringResource(Res.string.preview_move_up)
    val moveDownLabel = stringResource(Res.string.preview_move_down)
    val removeLabel = stringResource(Res.string.preview_remove)
    val showVideoLabel = stringResource(Res.string.preview_show_video)
    return this.semantics {
        onLongClick(label = showVideoLabel) { onShowVideo(); true }
        customActions = buildList {
            if (index > 0) add(CustomAccessibilityAction(moveUpLabel) { onMoveUp(); true })
            if (index < count - 1) add(CustomAccessibilityAction(moveDownLabel) { onMoveDown(); true })
            add(CustomAccessibilityAction(removeLabel) { onRemove(); true })
            add(CustomAccessibilityAction(showVideoLabel) { onShowVideo(); true })
        }
    }
}
