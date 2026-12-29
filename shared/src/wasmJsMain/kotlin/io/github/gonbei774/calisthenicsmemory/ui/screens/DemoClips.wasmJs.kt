// Web demo clips (Phase 4b): the same MP4s as Android (single source app/src/main/assets/demos, copied into the web build
// as data/demos by the `copyWebAssets` Gradle task), played by an HTML <video>: muted, playsinline, loop, autoplay, white
// background.
//
// Stacking: an element laid OVER the canvas (WebElementView) would also cover Compose dialogs, menus and scrims, which are
// drawn on the same canvas. So the <video> sits BEHIND the canvas (fixed, z-index -1) and the composable punches a
// transparent hole (BlendMode.Clear) of its own size into the canvas: the clip shows through exactly where the composable
// is, scrolls and clips with it, is covered by whatever Compose draws on top, and never receives taps (the canvas gets them).
package io.github.gonbei774.calisthenicsmemory.ui.screens

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.remember
import androidx.compose.foundation.layout.Box
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.graphics.BlendMode
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.boundsInWindow
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInWindow
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import app.calisthenics.domain.content.parseCatalog
import io.github.gonbei774.calisthenicsmemory.platform.PlatformContext
import io.github.gonbei774.calisthenicsmemory.platform.readCatalogText
import io.github.gonbei774.calisthenicsmemory.shared.resources.Res
import io.github.gonbei774.calisthenicsmemory.shared.resources.demo_clip_description
import org.jetbrains.compose.resources.stringResource
import org.w3c.dom.HTMLElement

/** The clip's URL, relative to the page. */
actual class DemoClip(val url: String)

actual object DemoClips {
    private var held: Set<String>? = null

    actual fun file(ctx: PlatformContext, id: String): DemoClip? {
        val h = held ?: parseCatalog(ctx.readCatalogText()).variations.filter { it.demonstrationHold }.map { it.id }.toSet().also { held = it }
        return file(ctx, id, h)
    }

    /** Same policy as Android: a held-back variation never plays, whatever asset exists. */
    actual fun file(ctx: PlatformContext, id: String, heldIds: Set<String>): DemoClip? =
        if (id in heldIds) null else DemoClip("data/demos/$id.mp4")
}

@JsFun("""(url) => {
  const wrap = document.createElement('div');
  const ws = wrap.style;
  ws.position = 'fixed'; ws.left = '0px'; ws.top = '0px'; ws.width = '0px'; ws.height = '0px'; ws.zIndex = '-1';
  ws.background = '#fff'; ws.pointerEvents = 'none'; ws.visibility = 'hidden'; ws.overflow = 'hidden';
  const v = document.createElement('video');
  v.muted = true; v.defaultMuted = true; v.loop = true; v.autoplay = true; v.playsInline = true; v.preload = 'auto';
  v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.setAttribute('webkit-playsinline', '');
  v.disablePictureInPicture = true; v.disableRemotePlayback = true; v.controls = false;
  v.dataset.calClip = url;
  const st = v.style;
  st.width = '100%'; st.height = '100%'; st.display = 'block';
  st.background = '#fff'; st.objectFit = 'contain'; st.pointerEvents = 'none'; st.opacity = '1';
  v.src = url;
  const play = () => { const p = v.play(); if (p && p.catch) p.catch(() => {}); };
  v.addEventListener('canplay', play);
  wrap.appendChild(v);
  document.body.appendChild(wrap);
  play();
  return wrap;
}""")
private external fun createClipVideo(url: String): HTMLElement

@JsFun("""(wrap, x, y, w, h, ct, cr, cb, cl, visible) => {
  const s = wrap.style;
  if (!visible || w <= 0 || h <= 0) { s.visibility = 'hidden'; return; }
  s.left = x + 'px';
  s.top = y + 'px';
  s.width = w + 'px';
  s.height = h + 'px';
  s.clipPath = 'inset(' + ct + 'px ' + cr + 'px ' + cb + 'px ' + cl + 'px)';
  s.visibility = 'visible';
}""")
private external fun placeClipVideo(wrap: HTMLElement, x: Double, y: Double, w: Double, h: Double, ct: Double, cr: Double, cb: Double, cl: Double, visible: Boolean)

@JsFun("(wrap, opacity) => { const v = wrap.firstChild; if (v && v.style) v.style.opacity = String(opacity); }")
private external fun setClipOpacity(wrap: HTMLElement, opacity: Double)

@JsFun("(wrap) => { const v = wrap.firstChild; try { if (v) { v.pause(); v.removeAttribute('src'); v.load(); } } catch (e) {} wrap.remove(); }")
private external fun releaseClipVideo(wrap: HTMLElement)

@JsFun("(wrap) => { const v = wrap.firstChild; if (!v) return; if (v.paused) { const p = v.play(); if (p && p.catch) p.catch(() => {}); } else v.pause(); }")
private external fun toggleClipVideo(wrap: HTMLElement)

/**
 * Same layout rules as the Android VideoView; the <video> sits inside a white backing wrapper behind the canvas so
 * [veil] fades the video cleanly onto pure white while Compose renders crisp unfaded text above the transparent hole.
 */
@Composable
actual fun DemoPlayer(file: DemoClip, controls: Boolean, onLoad: (String) -> Unit, minHeight: Dp, fit: Boolean, fillWidth: Boolean, veil: Float) {
    val description = stringResource(Res.string.demo_clip_description)
    val url = file.url
    val density = LocalDensity.current.density.toDouble()
    val video = remember(url) { createClipVideo(url) }
    androidx.compose.runtime.LaunchedEffect(video, veil) {
        setClipOpacity(video, (1.0 - veil.toDouble()).coerceIn(0.0, 1.0))
    }
    DisposableEffect(video) {
        onLoad(url)
        onDispose { releaseClipVideo(video) }
    }
    val size = when {
        fillWidth -> Modifier.fillMaxWidth().aspectRatio(4f / 3f)
        fit -> Modifier.heightIn(max = 260.dp).aspectRatio(4f / 3f)
        else -> Modifier.fillMaxWidth().heightIn(min = minHeight, max = 260.dp).aspectRatio(4f / 3f)
    }
    Box(
        size
            .semantics { contentDescription = description }
            .onGloballyPositioned { c ->
                val pos = c.positionInWindow()
                val vis = c.boundsInWindow()
                val fullW = c.size.width / density
                val fullH = c.size.height / density
                val visible = vis.width > 0f && vis.height > 0f
                val ct = if (visible) ((vis.top - pos.y) / density).coerceAtLeast(0.0) else 0.0
                val cl = if (visible) ((vis.left - pos.x) / density).coerceAtLeast(0.0) else 0.0
                val cr = if (visible) ((pos.x + c.size.width - vis.right) / density).coerceAtLeast(0.0) else 0.0
                val cb = if (visible) ((pos.y + c.size.height - vis.bottom) / density).coerceAtLeast(0.0) else 0.0
                placeClipVideo(video, pos.x / density, pos.y / density, fullW, fullH, ct, cr, cb, cl, visible)
            }
            .drawBehind { drawRect(Color.Transparent, blendMode = BlendMode.Clear) }
            .then(if (controls) Modifier.clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) { toggleClipVideo(video) } else Modifier),
    )
}
