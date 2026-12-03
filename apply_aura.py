from pathlib import Path
root=Path('.')
def read(rel): return (root/rel).read_text()
def write(rel,s): (root/rel).write_text(s)

# Identity
p='app/build.gradle.kts'; s=read(p); s=s.replace('applicationId = "org.videomator"','applicationId = "com.auracut.editor"').replace('versionCode = 10','versionCode = 100').replace('versionName = "0.7.0"','versionName = "1.0.0"'); write(p,s)
p='app/src/main/AndroidManifest.xml'; s=read(p).replace('android:label="Videomator"','android:label="AuraCut"'); write(p,s)

# Particle model
p='app/src/main/java/org/videomator/domain/model/audio/Project.kt'; s=read(p)
s=s.replace('import org.videomator.domain.model.video.VideoTrack\n','import org.videomator.domain.model.video.VideoTrack\nimport org.videomator.domain.model.video.ParticleLayer\n')
s=s.replace('    var exportQualityScale: Float = 1.0f,\n','    var exportQualityScale: Float = 1.0f,\n    var particleLayer: ParticleLayer = ParticleLayer(),\n'); write(p,s)
particle='''package org.videomator.domain.model.video

import java.io.Serializable

data class ParticleLayer(
    var enabled: Boolean = false,
    var type: String = TYPE_DUST,
    var amount: Int = 35,
    var size: Float = 2.5f,
    var speed: Float = 1.0f,
    var opacity: Float = 0.45f,
    var direction: Float = 90f,
    var randomness: Float = 0.65f,
) : Serializable {
    companion object {
        const val TYPE_DUST = "Dust"
        const val TYPE_SPARK = "Spark"
        const val TYPE_SNOW = "Snow"
        const val TYPE_RAIN = "Rain"
        const val TYPE_FIREFLY = "Firefly"
        const val TYPE_FLOATING_LIGHT = "Floating Light"
        const val TYPE_BUBBLE = "Bubble"
        const val TYPE_ENERGY = "Energy"
        val TYPES = listOf(TYPE_DUST, TYPE_SPARK, TYPE_SNOW, TYPE_RAIN, TYPE_FIREFLY, TYPE_FLOATING_LIGHT, TYPE_BUBBLE, TYPE_ENERGY)
    }
}
'''
write('app/src/main/java/org/videomator/domain/model/video/ParticleLayer.kt',particle)

# Renderer
renderer='''package org.videomator.data.engine.video

import kotlin.math.cos
import kotlin.math.sin

object ParticleRenderer {
    fun apply(frame: YuvFrame, config: org.videomator.domain.model.video.ParticleLayer, timeMs: Long): YuvFrame {
        if (!config.enabled || config.amount <= 0 || config.opacity <= 0f) return frame
        val y = frame.y.copyOf(); val u = frame.u.copyOf(); val v = frame.v.copyOf()
        val count = config.amount.coerceIn(1, 120)
        val t = timeMs / 1000f * config.speed.coerceIn(0f, 3f)
        fun hash(n: Long): Float { var x=n xor (n ushr 33); x*=0xff51afd7ed558ccdl; x=x xor (x ushr 33); x*=0xc4ceb9fe1a85ec53L; x=x xor (x ushr 33); return (x and 0x7fffffffL)/2147483647f }
        val dir=Math.toRadians(config.direction.toDouble()); val dx=cos(dir).toFloat(); val dy=sin(dir).toFloat(); val a=config.opacity.coerceIn(0f,1f)
        fun dot(cx:Int,cy:Int,r:Int){ val rr=r.coerceAtLeast(1); for(yy in (cy-rr).coerceAtLeast(0)..(cy+rr).coerceAtMost(frame.height-1)) for(xx in (cx-rr).coerceAtLeast(0)..(cx+rr).coerceAtMost(frame.width-1)){ val ex=xx-cx; val ey=yy-cy; if(ex*ex+ey*ey<=rr*rr){ val yi=yy*frame.rowStrideY+xx; val old=y[yi].toInt() and 255; y[yi]=(old+((255-old)*a)).toInt().coerceIn(0,255).toByte(); val ci=(yy/2)*frame.rowStrideU+(xx/2); if(ci<u.size) u[ci]=((u[ci].toInt() and 255)+((128-(u[ci].toInt() and 255))*a)).toInt().coerceIn(0,255).toByte(); if(ci<v.size) v[ci]=((v[ci].toInt() and 255)+((128-(v[ci].toInt() and 255))*a)).toInt().coerceIn(0,255).toByte() } } }
        for(i in 0 until count){ val h1=hash(i*17L+7); val h2=hash(i*31L+11); val h3=hash(i*47L+19); var x=h1*frame.width; var yy=h2*frame.height; when(config.type){
            org.videomator.domain.model.video.ParticleLayer.TYPE_RAIN -> { val tr=(h3+t*(0.2f+0.4f*h1))%1f; x=(x+dx*frame.width*tr*0.3f)%frame.width; yy=(yy+dy*frame.height*tr)%frame.height; val steps=(config.size*(4f+8f*h3)).toInt().coerceIn(2,16); repeat(steps){k->val px=(x+dx*k).toInt(); val py=(yy+dy*k).toInt(); if(px in 0 until frame.width&&py in 0 until frame.height)dot(px,py,1)} }
            org.videomator.domain.model.video.ParticleLayer.TYPE_SNOW, org.videomator.domain.model.video.ParticleLayer.TYPE_BUBBLE -> { yy=(yy+dy*frame.height*t*(0.05f+0.12f*h3))%frame.height; x=(x+sin(t+h3*7f)*frame.width*0.04f*config.randomness)%frame.width; dot(x.toInt(),yy.toInt(),(config.size*(0.6f+1.4f*h3)).toInt().coerceAtLeast(1)) }
            else -> { x=(x+dx*frame.width*t*(0.01f+0.06f*h3))%frame.width; yy=(yy+dy*frame.height*t*(0.01f+0.06f*h2))%frame.height; dot(x.toInt(),yy.toInt(),(config.size*(0.6f+1.3f*h3)).toInt().coerceAtLeast(1)) }
        }}
        return YuvFrame(frame.width,frame.height,y,u,v,frame.rowStrideY,frame.rowStrideU,frame.rowStrideV)
    }
}
'''
write('app/src/main/java/org/videomator/data/engine/video/ParticleRenderer.kt',renderer)

# Export integration
p='app/src/main/java/org/videomator/data/engine/video/MediaCodecVideoProcessor.kt'; s=read(p)
s=s.replace('import org.videomator.domain.model.video.', 'import org.videomator.domain.model.video.', 1)
target='''        }
        return frame
    }

    /**
     * Reads the raw source frame'''
repl='''        }
        return ParticleRenderer.apply(frame, project.particleLayer, tMs)
    }

    /**
     * Reads the raw source frame'''
if 'ParticleRenderer.apply(frame, project.particleLayer, tMs)' not in s:
    if target not in s: raise RuntimeError('export marker missing')
    s=s.replace(target,repl,1)
write(p,s)

# ViewModel state
p='app/src/main/java/org/videomator/presentation/screen/editor/EditorViewModel.kt'; s=read(p)
s=s.replace('import org.videomator.domain.model.video.VideoResolution\n','import org.videomator.domain.model.video.VideoResolution\nimport org.videomator.domain.model.video.ParticleLayer\n')
s=s.replace('    fun setProjectTempo(bpm: Float) {','''    fun setParticleLayer(config: ParticleLayer) {
        val project = currentProject ?: return
        publish(project.copy(particleLayer = config))
    }

    fun setProjectTempo(bpm: Float) {''')
s=s.replace('    val overlays: List<OverlayPreviewState> = emptyList(),\n','    val overlays: List<OverlayPreviewState> = emptyList(),\n    val particleLayer: ParticleLayer = ParticleLayer(),\n')
write(p,s)

# Preview overlay
p='app/src/main/java/org/videomator/presentation/screen/editor/VideoEditor.kt'; s=read(p)
s=s.replace('import androidx.compose.foundation.Image\n','import androidx.compose.foundation.Canvas\nimport androidx.compose.foundation.Image\n')
s=s.replace('import org.videomator.domain.model.video.VideoTrack\n','import org.videomator.domain.model.video.VideoTrack\nimport org.videomator.domain.model.video.ParticleLayer\n')
s=s.replace('import kotlin.math.roundToInt\n','import kotlin.math.roundToInt\nimport kotlin.math.cos\nimport kotlin.math.sin\n')
if 'previewState.particleLayer.enabled' not in s:
    block='''            if (previewState.particleLayer.enabled) {
                val cfg = previewState.particleLayer
                Canvas(Modifier.fillMaxSize()) {
                    val n=cfg.amount.coerceIn(1,120); val time=playheadMs/1000f*cfg.speed.coerceIn(0f,3f)
                    val dir=Math.toRadians(cfg.direction.toDouble()); val dx=cos(dir).toFloat(); val dy=sin(dir).toFloat()
                    fun rnd(i:Int,salt:Int):Float { val z=sin((i*12.9898+salt*78.233).toDouble())*43758.5453; return (z-kotlin.math.floor(z)).toFloat() }
                    repeat(n){i-> var x=rnd(i,1); var y=rnd(i,2); x=(x+dx*time*(0.01f+0.06f*rnd(i,3)))%1f; y=(y+dy*time*(0.01f+0.06f*rnd(i,4)))%1f; if(x<0)x+=1f;if(y<0)y+=1f; val pulse=0.55f+0.45f*sin(time*2f+rnd(i,5)*6.28f); val r=(cfg.size*(0.7f+1.3f*rnd(i,6))).coerceAtLeast(1f); val color=when(cfg.type){ParticleLayer.TYPE_ENERGY->Color(0xFF8EE7FF);ParticleLayer.TYPE_FLOATING_LIGHT,ParticleLayer.TYPE_FIREFLY->Color(0xFFFFF2A6);else->Color.White}; drawCircle(color.copy(alpha=(cfg.opacity*pulse).coerceIn(0f,1f)),r,androidx.compose.ui.geometry.Offset(x*size.width,y*size.height)) }
                }
            }

'''
    if '            previewState.overlays.forEach { ov ->' not in s: raise RuntimeError('preview marker missing')
    s=s.replace('            previewState.overlays.forEach { ov ->',block+'            previewState.overlays.forEach { ov ->',1)
write(p,s)

# Editor import + particle menu
p='app/src/main/java/org/videomator/presentation/screen/editor/EditorScreen.kt'; s=read(p)
s=s.replace('import org.videomator.domain.model.video.VideoResolution\n','import org.videomator.domain.model.video.VideoResolution\nimport org.videomator.domain.model.video.ParticleLayer\n')
s=s.replace('    var showRecordDialog by remember { mutableStateOf(false) }\n','    var showRecordDialog by remember { mutableStateOf(false) }\n    var showParticleDialog by remember { mutableStateOf(false) }\n')
if 'Import picture (JPG/PNG/WebP)' not in s:
    s=s.replace('                                DropdownMenuItem(\n                                    text = { Text("Split all at playhead") },','''                                DropdownMenuItem(
                                    text = { Text("Import picture (JPG/PNG/WebP)") },
                                    onClick = { showTopMenu=false; picturePicker.launch(arrayOf("image/jpeg","image/png","image/webp","image/*")) }
                                )
                                DropdownMenuItem(
                                    text = { Text("Particle layer") },
                                    onClick = { showTopMenu=false; showParticleDialog=true }
                                )
                                DropdownMenuItem(
                                    text = { Text("Split all at playhead") },''',1)
if 'if (showParticleDialog)' not in s:
    s=s.replace('    if (showExportDialog) {','''    if (showParticleDialog) {
        ParticleLayerDialog(initial=project.particleLayer,onDismiss={showParticleDialog=false},onApply={viewModel.setParticleLayer(it);showParticleDialog=false})
    }

    if (showExportDialog) {''',1)
if 'val picturePicker = rememberLauncherForActivityResult' not in s:
    marker='    val importVideoPicker = rememberLauncherForActivityResult('
    if marker not in s: raise RuntimeError('picker marker missing')
    picker='''    val picturePicker = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenMultipleDocuments()
    ) { uris: List<Uri>? ->
        val picked=uris.orEmpty().filterNotNull()
        if(picked.isNotEmpty()){ viewModel.importMediaList(picked,context) }
    }

'''
    s=s.replace(marker,picker+marker,1)
write(p,s)
print("AuraCut patch ready")
