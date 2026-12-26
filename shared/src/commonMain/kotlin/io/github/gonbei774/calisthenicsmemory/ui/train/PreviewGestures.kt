package io.github.gonbei774.calisthenicsmemory.ui.train

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.scrollBy
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.LayoutCoordinates
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.CustomAccessibilityAction
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.customActions
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.zIndex
import app.calisthenics.domain.model.ExerciseVariation
import io.github.gonbei774.calisthenicsmemory.platform.currentPlatformContext
import io.github.gonbei774.calisthenicsmemory.shared.resources.*
import io.github.gonbei774.calisthenicsmemory.ui.components.ExercisePicture
import io.github.gonbei774.calisthenicsmemory.ui.icons.Icons
import io.github.gonbei774.calisthenicsmemory.ui.icons.filled.Close
import io.github.gonbei774.calisthenicsmemory.ui.screens.DemoClips
import io.github.gonbei774.calisthenicsmemory.ui.screens.DemoPlayer
import io.github.gonbei774.calisthenicsmemory.ui.theme.Spacing
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import org.jetbrains.compose.resources.stringResource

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

/**
 * Inline 4:3 picture/clip for Preview cards.
 * When closed: a 152 dp wide (114 dp tall) 4:3 picture on white with a small play mark.
 * When playing: full card width at 4:3 on white, looping muted; tapping again closes it.
 */
@Composable
fun PreviewCardMedia(
    variationId: String,
    variation: ExerciseVariation?,
    name: String,
    playing: Boolean,
    onToggle: () -> Unit,
    toggleTag: String,
    playerTag: String,
    modifier: Modifier = Modifier,
) {
    val ctx = currentPlatformContext()
    val showVideoLabel = stringResource(Res.string.preview_show_video)
    val closeVideoLabel = stringResource(Res.string.preview_video_close)
    val shape = RoundedCornerShape(12.dp)
    val borderColor = MaterialTheme.colorScheme.outlineVariant
    val boxSize = if (playing) Modifier.fillMaxWidth().aspectRatio(4f / 3f) else Modifier.width(152.dp).aspectRatio(4f / 3f)
    Box(
        modifier
            .then(boxSize)
            .clip(shape)
            .background(Color.White)
            .border(BorderStroke(1.dp, borderColor), shape)
            .clickable(role = Role.Button, onClickLabel = if (playing) closeVideoLabel else showVideoLabel, onClick = onToggle)
            .semantics { contentDescription = if (playing) closeVideoLabel else showVideoLabel }
            .testTag(toggleTag),
        contentAlignment = Alignment.Center,
    ) {
        if (playing) {
            Box(Modifier.fillMaxSize().testTag(playerTag), contentAlignment = Alignment.Center) {
                if (variation?.demonstrationHold == true) {
                    Text(
                        variation.instructions.joinToString(" ").ifBlank { stringResource(Res.string.progress_teaching_hold) },
                        Modifier.padding(Spacing.m),
                        style = MaterialTheme.typography.bodyMedium,
                        color = Color.Black,
                    )
                } else {
                    val clip = remember(variationId) { DemoClips.file(ctx, variationId) }
                    if (clip != null) DemoPlayer(clip, controls = false, fillWidth = true)
                    else Text(variation?.instructions?.firstOrNull().orEmpty().ifBlank { name }, Modifier.padding(Spacing.m), style = MaterialTheme.typography.bodyMedium, color = Color.Black)
                }
            }
            Box(
                Modifier.align(Alignment.TopEnd).padding(6.dp).size(28.dp).clip(CircleShape).background(Color.Black.copy(alpha = 0.55f)),
                contentAlignment = Alignment.Center,
            ) {
                Icon(Icons.Filled.Close, contentDescription = closeVideoLabel, tint = Color.White, modifier = Modifier.size(16.dp))
            }
        } else {
            ExercisePicture(variationId, name, Modifier.fillMaxSize())
            Box(
                Modifier.align(Alignment.BottomEnd).padding(6.dp).size(26.dp).clip(CircleShape).background(Color.Black.copy(alpha = 0.6f)),
                contentAlignment = Alignment.Center,
            ) {
                Canvas(Modifier.size(11.dp)) {
                    val p = Path().apply {
                        moveTo(size.width * 0.2f, size.height * 0.1f)
                        lineTo(size.width * 0.9f, size.height * 0.5f)
                        lineTo(size.width * 0.2f, size.height * 0.9f)
                        close()
                    }
                    drawPath(p, Color.White)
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
    private var viewportCoords: LayoutCoordinates? = null
    private var viewportHeightPx = 0
    private val itemCoords = mutableMapOf<String, LayoutCoordinates>()

    // Active drag session snapshot so swaps survive synchronous multi-step drags and keep exact neighbour strides.
    private var sessionOrder = mutableListOf<String>()
    private var sessionIndex = -1
    private var sessionSlotTop = 0f
    private val sessionHeights = mutableMapOf<String, Float>()
    private val sessionStrides = mutableMapOf<String, Float>()
    private var dragStartFingerContentY = 0f
    private var dragStartFingerViewportY = 0f
    private var lastFingerViewportY = 0f
    private var cumulativeSwapShift = 0f
    private var activeOnMove: ((Int, Int) -> Unit)? = null
    private var autoScrollJob: Job? = null
    private var autoScrollDirection = 0f

    fun reportViewport(coords: LayoutCoordinates) {
        viewportCoords = coords
        if (coords.size.height > 0) viewportHeightPx = coords.size.height
    }

    private fun toViewportY(coords: LayoutCoordinates?, localPosition: Offset): Float? {
        val vp = viewportCoords ?: return null
        if (!vp.isAttached || coords == null || !coords.isAttached) return null
        return coords.localToRoot(localPosition).y - vp.positionInRoot().y
    }

    private fun topInContent(coords: LayoutCoordinates?): Float? {
        val vp = viewportCoords ?: return null
        if (!vp.isAttached || coords == null || !coords.isAttached) return null
        return (coords.positionInRoot().y - vp.positionInRoot().y) + scrollState.value
    }

    private fun autoScrollSpeedPx(viewportY: Float): Float {
        val vh = viewportHeightPx.toFloat()
        if (vh <= 0f) return 0f
        val edge = vh * 0.14f
        return when {
            viewportY < edge && viewportY <= dragStartFingerViewportY -> -18f
            viewportY > vh - edge && viewportY >= dragStartFingerViewportY -> 18f
            else -> 0f
        }
    }

    fun dragModifier(key: String, index: Int, count: Int, onMove: (Int, Int) -> Unit): Modifier {
        val active = draggingKey == key
        return Modifier
            .onGloballyPositioned { coords -> itemCoords[key] = coords }
            .zIndex(if (active) 10f else 0f)
            .graphicsLayer {
                translationY = if (active) dragOffsetY else 0f
                shadowElevation = if (active) 12f else 0f
            }
    }

    private fun startDrag(
        key: String,
        orderedKeys: List<String>,
        fallbackIndex: Int,
        startFingerViewportY: Float,
        onMove: (Int, Int) -> Unit,
    ) {
        autoScrollJob?.cancel()
        autoScrollJob = null
        autoScrollDirection = 0f

        sessionOrder = orderedKeys.ifEmpty { listOf(key) }.toMutableList()
        sessionIndex = sessionOrder.indexOf(key).takeIf { it >= 0 } ?: fallbackIndex.coerceIn(0, sessionOrder.lastIndex)
        sessionHeights.clear()
        sessionStrides.clear()

        val tops = sessionOrder.map { k -> topInContent(itemCoords[k]) }
        val heights = sessionOrder.map { k -> itemCoords[k]?.takeIf { it.isAttached && it.size.height > 0 }?.size?.height?.toFloat() ?: 160f }
        var lastMeasuredGap = 0f
        for (j in 0 until sessionOrder.lastIndex) {
            val t0 = tops[j]
            val t1 = tops[j + 1]
            if (t0 != null && t1 != null) {
                lastMeasuredGap = maxOf(0f, (t1 - t0) - heights[j])
            }
        }
        for (j in sessionOrder.indices) {
            val k = sessionOrder[j]
            val h = heights[j]
            val stride = if (j < sessionOrder.lastIndex && tops[j] != null && tops[j + 1] != null) {
                maxOf(h, tops[j + 1]!! - tops[j]!!)
            } else {
                h + lastMeasuredGap
            }
            sessionHeights[k] = h
            sessionStrides[k] = stride
        }
        sessionSlotTop = tops.getOrNull(sessionIndex) ?: 0f
        dragStartFingerContentY = startFingerViewportY + scrollState.value
        dragStartFingerViewportY = startFingerViewportY
        lastFingerViewportY = startFingerViewportY
        cumulativeSwapShift = 0f
        activeOnMove = onMove
        draggingKey = key
        dragOffsetY = 0f
    }

    private fun updateDragPosition(fingerViewportY: Float) {
        if (draggingKey == null) return
        lastFingerViewportY = fingerViewportY
        dragOffsetY = (lastFingerViewportY + scrollState.value) - dragStartFingerContentY - cumulativeSwapShift
        checkSwaps()
        updateAutoScroll()
    }

    private fun checkSwaps() {
        val key = draggingKey ?: return
        while (true) {
            val cur = sessionIndex
            val dragH = sessionHeights[key] ?: 160f
            val dragStride = sessionStrides[key] ?: dragH
            val dragVisualCenter = sessionSlotTop + dragOffsetY + dragH * 0.5f

            if (cur < sessionOrder.lastIndex) {
                val nextKey = sessionOrder[cur + 1]
                val nextH = sessionHeights[nextKey] ?: 160f
                val nextStride = sessionStrides[nextKey] ?: nextH
                val nextCenter = sessionSlotTop + dragStride + nextH * 0.5f
                if (dragVisualCenter > nextCenter) {
                    activeOnMove?.invoke(cur, cur + 1)
                    sessionOrder[cur] = nextKey
                    sessionOrder[cur + 1] = key
                    sessionIndex = cur + 1
                    sessionSlotTop += nextStride
                    cumulativeSwapShift += nextStride
                    dragOffsetY = (lastFingerViewportY + scrollState.value) - dragStartFingerContentY - cumulativeSwapShift
                    continue
                }
            }
            if (cur > 0) {
                val prevKey = sessionOrder[cur - 1]
                val prevH = sessionHeights[prevKey] ?: 160f
                val prevStride = sessionStrides[prevKey] ?: prevH
                val prevCenter = sessionSlotTop - prevStride + prevH * 0.5f
                if (dragVisualCenter < prevCenter) {
                    activeOnMove?.invoke(cur, cur - 1)
                    sessionOrder[cur] = prevKey
                    sessionOrder[cur - 1] = key
                    sessionIndex = cur - 1
                    sessionSlotTop -= prevStride
                    cumulativeSwapShift -= prevStride
                    dragOffsetY = (lastFingerViewportY + scrollState.value) - dragStartFingerContentY - cumulativeSwapShift
                    continue
                }
            }
            break
        }
    }

    private fun updateAutoScroll() {
        val key = draggingKey
        if (key == null) {
            autoScrollJob?.cancel()
            autoScrollJob = null
            autoScrollDirection = 0f
            return
        }
        val speed = autoScrollSpeedPx(lastFingerViewportY)
        val canScroll = (speed < 0f && scrollState.canScrollBackward) || (speed > 0f && scrollState.canScrollForward)
        if (speed == 0f || !canScroll) {
            autoScrollJob?.cancel()
            autoScrollJob = null
            autoScrollDirection = 0f
            return
        }
        if (autoScrollJob?.isActive == true && autoScrollDirection == speed) return
        autoScrollJob?.cancel()
        autoScrollDirection = speed
        autoScrollJob = scope.launch {
            while (isActive && draggingKey == key) {
                val s = autoScrollSpeedPx(lastFingerViewportY)
                if (s == 0f) break
                val before = scrollState.value
                val consumed = scrollState.scrollBy(s)
                if (consumed == 0f && scrollState.value == before) break
                dragOffsetY = (lastFingerViewportY + scrollState.value) - dragStartFingerContentY - cumulativeSwapShift
                checkSwaps()
                withFrameNanos { }
            }
            autoScrollJob = null
            autoScrollDirection = 0f
        }
    }

    fun finishDrag() {
        autoScrollJob?.cancel()
        autoScrollJob = null
        autoScrollDirection = 0f
        draggingKey = null
        dragOffsetY = 0f
        sessionOrder.clear()
        sessionIndex = -1
        sessionSlotTop = 0f
        sessionHeights.clear()
        sessionStrides.clear()
        dragStartFingerContentY = 0f
        dragStartFingerViewportY = 0f
        lastFingerViewportY = 0f
        cumulativeSwapShift = 0f
        activeOnMove = null
    }

    /** Immediate vertical drag modifier for the grip handle (works with both mouse and touch). */
    @Composable
    fun gripDragModifier(
        key: String,
        index: Int,
        count: Int,
        onMove: (Int, Int) -> Unit,
        orderedKeys: List<String> = emptyList(),
    ): Modifier {
        val haptic = LocalHapticFeedback.current
        val indexRef = rememberUpdatedState(index)
        val moveRef = rememberUpdatedState(onMove)
        val keysRef = rememberUpdatedState(orderedKeys)
        var gripCoords by remember(key) { mutableStateOf<LayoutCoordinates?>(null) }
        return Modifier
            .onGloballyPositioned { gripCoords = it }
            .pointerInput(key) {
                awaitEachGesture {
                    val down = awaitFirstDown(requireUnconsumed = false)
                    // Never hijack touches that fall outside the grip box itself (e.g. expanded touch bounds overlapping the exercise name).
                    if (down.position.x < 0f || down.position.x > size.width.toFloat() ||
                        down.position.y < 0f || down.position.y > size.height.toFloat()
                    ) return@awaitEachGesture
                    down.consume()
                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                    val startViewportY = toViewportY(gripCoords, down.position) ?: (viewportHeightPx * 0.5f)
                    startDrag(key, keysRef.value, indexRef.value, startViewportY, moveRef.value)
                    try {
                        while (true) {
                            val event = awaitPointerEvent()
                            val change = event.changes.firstOrNull { it.id == down.id } ?: break
                            if (!change.pressed) break
                            change.consume()
                            val vy = toViewportY(gripCoords, change.position) ?: lastFingerViewportY
                            updateDragPosition(vy)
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
        customActions = buildList {
            if (index > 0) add(CustomAccessibilityAction(moveUpLabel) { onMoveUp(); true })
            if (index < count - 1) add(CustomAccessibilityAction(moveDownLabel) { onMoveDown(); true })
            add(CustomAccessibilityAction(removeLabel) { onRemove(); true })
            add(CustomAccessibilityAction(showVideoLabel) { onShowVideo(); true })
        }
    }
}
