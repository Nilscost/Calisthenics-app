package io.github.gonbei774.calisthenicsmemory.ui

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import io.github.gonbei774.calisthenicsmemory.R
import io.github.gonbei774.calisthenicsmemory.ui.screens.DemoPlayer
import io.github.gonbei774.calisthenicsmemory.ui.screens.configureSilentDemo
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.File
import kotlin.io.path.createTempDirectory

/** V01 / K1: when the block changes (stretch -> Split Squat), the player must load the new clip. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xxhdpi")
class DemoPlayerTest {
    @get:Rule val rule = createComposeRule()

    @Test fun changingTheFileLoadsTheNewClip() {
        val dir = createTempDirectory("clips").toFile()
        val a = File(dir, "calf-stretch.mp4").apply { writeBytes(ByteArray(8)) }
        val b = File(dir, "split-squat.mp4").apply { writeBytes(ByteArray(8)) }
        val loaded = mutableListOf<String>()
        var file by mutableStateOf(a)
        rule.setContent { DemoPlayer(file, controls = false, onLoad = { loaded += it }) }
        rule.waitForIdle()
        assertEquals(listOf(a.absolutePath), loaded)
        file = b
        rule.waitForIdle()
        assertEquals(listOf(a.absolutePath, b.absolutePath), loaded)
        file = a
        rule.waitForIdle()
        assertEquals(listOf(a.absolutePath, b.absolutePath, a.absolutePath), loaded)
    }

    @Test fun sameFileDoesNotReload() {
        val a = File(createTempDirectory("clips").toFile(), "x.mp4").apply { writeBytes(ByteArray(8)) }
        val loaded = mutableListOf<String>()
        var tick by mutableStateOf(0)
        rule.setContent { tick; DemoPlayer(a, controls = false, onLoad = { loaded += it }) }
        rule.waitForIdle(); tick++; rule.waitForIdle()
        assertEquals(1, loaded.size)
    }

    /** Spotify bug: VideoView takes AUDIOFOCUS_GAIN by default, pausing external music on every exercise change. */
    @Test fun demoVideoViewNeverRequestsAudioFocus() {
        val ctx = androidx.test.core.app.ApplicationProvider.getApplicationContext<android.content.Context>()
        val v = android.widget.VideoView(ctx)
        val f = android.widget.VideoView::class.java.getDeclaredField("mAudioFocusType").apply { isAccessible = true }
        assertEquals(android.media.AudioManager.AUDIOFOCUS_GAIN, f.getInt(v))
        v.configureSilentDemo()
        assertEquals(android.media.AudioManager.AUDIOFOCUS_NONE, f.getInt(v))
    }

    /** P4-04: both 480x360 and 960x720 clips are 4:3, so the player container keeps a 4:3 ratio without stretching. */
    @Test fun demoPlayerUsesFourByThreeAspectRatio() {
        val ctx = androidx.test.core.app.ApplicationProvider.getApplicationContext<android.content.Context>()
        val a = File(createTempDirectory("clips").toFile(), "x.mp4").apply { writeBytes(ByteArray(8)) }
        rule.setContent { DemoPlayer(a, controls = false, fit = true) }
        rule.waitForIdle()
        val bounds = rule.onNodeWithContentDescription(ctx.getString(R.string.demo_clip_description)).getUnclippedBoundsInRoot()
        val w = bounds.right.value - bounds.left.value
        val h = bounds.bottom.value - bounds.top.value
        org.junit.Assert.assertTrue("expected 4:3 aspect ratio, got ${w}x${h} (ratio=${w / h})", kotlin.math.abs((w / h) - (4f / 3f)) < 0.05f)
    }
}
