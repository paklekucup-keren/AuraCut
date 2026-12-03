from pathlib import Path
import re

p=Path("videomator/app/src/main/java/org/videomator/data/engine/video/ParticleRenderer.kt")
s=p.read_text()
s=re.sub(r'0x[0-9a-fA-F]+[lL]', lambda m: str(int(m.group(0)[:-1],16)-(1<<64) if int(m.group(0)[:-1],16) >= (1<<63) else int(m.group(0)[:-1],16))+"L", s)
p.write_text(s)

p=Path("videomator/app/src/main/java/org/videomator/presentation/screen/editor/EditorScreen.kt")
s=p.read_text()
lines=s.splitlines()
out=[]
for line in lines:
    if "ParticleLayerDialog(" in line and "private fun" not in line:
        indent=line[:len(line)-len(line.lstrip())]
        out.append(indent+"ParticleLayerDialog(initial=ParticleLayer(), onDismiss={ showParticleDialog=false }, onApply={ viewModel.setParticleLayer(it); showParticleDialog=false })")
    else:
        out.append(line)
s="\n".join(out)+"\n"

if "private fun ParticleLayerDialog(" not in s:
    s += r'''
@Composable
private fun ParticleLayerDialog(
    initial: ParticleLayer,
    onDismiss: () -> Unit,
    onApply: (ParticleLayer) -> Unit
) {
    var enabled by remember { mutableStateOf(initial.enabled) }
    var amount by remember { mutableStateOf(initial.amount.toFloat()) }
    var size by remember { mutableStateOf(initial.size) }
    var speed by remember { mutableStateOf(initial.speed) }
    var opacity by remember { mutableStateOf(initial.opacity) }
    var direction by remember { mutableStateOf(initial.direction) }
    var randomness by remember { mutableStateOf(initial.randomness) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Particle Layer") },
        text = {
            Column {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = enabled, onCheckedChange = { enabled = it })
                    Text("Enable")
                }
                Slider(value=amount,onValueChange={amount=it},valueRange=1f..120f)
                Text("Amount: " + amount.toInt())
                Slider(value=size,onValueChange={size=it},valueRange=1f..8f)
                Text("Size: " + "%.1f".format(size))
                Slider(value=speed,onValueChange={speed=it},valueRange=0f..3f)
                Text("Speed: " + "%.1f".format(speed))
                Slider(value=opacity,onValueChange={opacity=it},valueRange=0f..1f)
                Text("Opacity: " + "%.2f".format(opacity))
                Slider(value=direction,onValueChange={direction=it},valueRange=0f..360f)
                Text("Direction: " + direction.toInt() + "°")
                Slider(value=randomness,onValueChange={randomness=it},valueRange=0f..1f)
                Text("Randomness: " + "%.2f".format(randomness))
            }
        },
        confirmButton = {
            TextButton(onClick={
                onApply(ParticleLayer(
                    enabled=enabled,
                    amount=amount.toInt(),
                    size=size,
                    speed=speed,
                    opacity=opacity,
                    direction=direction,
                    randomness=randomness
                ))
            }) { Text("Apply") }
        },
        dismissButton = { TextButton(onClick=onDismiss) { Text("Cancel") } }
    )
}
'''
p.write_text(s)


# Robust image detection for Android document/media providers.
# Some providers return a numeric MediaStore URI and no useful extension in
# Uri.lastPathSegment, so extension-only detection can incorrectly route an
# image into the audio importer.
p=Path("videomator/app/src/main/java/org/videomator/presentation/screen/editor/EditorViewModel.kt")
s=p.read_text()
if "import android.provider.OpenableColumns" not in s:
    s=s.replace("import android.net.Uri\n", "import android.net.Uri\nimport android.provider.OpenableColumns\n", 1)
old='''    private fun isImageFileUri(uri: Uri): Boolean {
        val ext = uri.lastPathSegment?.substringAfterLast('.', "")?.lowercase().orEmpty()
        return ext in setOf("jpg", "jpeg", "png", "webp")
    }'''
new='''    private fun isImageFileUri(context: Context, uri: Uri): Boolean {
        val resolver = context.contentResolver
        val mime = resolver.getType(uri)?.lowercase().orEmpty()
        if (mime.startsWith("image/")) return true

        val uriExt = uri.lastPathSegment
            ?.substringAfterLast('.', "")
            ?.lowercase()
            .orEmpty()
        if (uriExt in setOf("jpg", "jpeg", "png", "webp")) return true

        return runCatching {
            resolver.query(
                uri,
                arrayOf(OpenableColumns.DISPLAY_NAME),
                null,
                null,
                null
            )?.use { cursor ->
                if (!cursor.moveToFirst()) return@use false
                val name = cursor.getString(0)?.lowercase().orEmpty()
                name.substringAfterLast('.') in setOf("jpg", "jpeg", "png", "webp")
            } ?: false
        }.getOrDefault(false)
    }'''
if old in s:
    s=s.replace(old,new,1)
s=s.replace("mime.startsWith(\"image/\") || isImageFileUri(uri)", "mime.startsWith(\"image/\") || isImageFileUri(context, uri)")
p.write_text(s)

# Make the dedicated Picture Import button use the same robust routing and
# honor the currently selected layer/drop position.
p=Path("videomator/app/src/main/java/org/videomator/presentation/screen/editor/EditorScreen.kt")
s=p.read_text()
old='''        if(picked.isNotEmpty()){ viewModel.importMediaList(picked,context) }'''
new='''        if (picked.isNotEmpty()) {
            val target = selectedVideoDropPoint
            viewModel.importMediaList(
                picked,
                context,
                target?.first ?: selectedVideoTrackId,
                target?.second
            )
        }'''
if old in s:
    s=s.replace(old,new,1)
p.write_text(s)


# Allow Picture Import when the project has no base video.
# The first still image becomes the base visual track; later images can be PiP overlays.
p=Path("videomator/app/src/main/java/org/videomator/presentation/screen/editor/EditorViewModel.kt")
s=p.read_text()
s=s.replace(
"""        if (project.baseVideoTrack == null) {
            _messages.value = "Import a video first: image overlays (PiP) need a base video"
            return
        }
        val drop = _selectedVideoDropPoint.value""",
"""        val drop = _selectedVideoDropPoint.value"""
)
old="""        // Images go to an overlay (PiP) track only
        var targetTrackId = requestedTrackId
            ?.takeIf { project.findVideoTrack(it)?.isOverlay == true }
            ?: project.overlayVideoTracks.firstOrNull()?.id
        var workingProject = project"""
new="""        // AuraCut: a picture is a normal visual clip. Respect the video
        // layer selected by the user; it may be the base layer or any PiP layer.
        var targetTrackId = if (project.baseVideoTrack == null) {
            null
        } else {
            requestedTrackId
                ?.takeIf { project.findVideoTrack(it) != null }
                ?: project.overlayVideoTracks.firstOrNull()?.id
                ?: project.baseVideoTrack?.id
        }
        var workingProject = project"""
if old in s: s=s.replace(old,new,1)
old2="""        if (targetTrackId == null) {
            val newTrack = VideoTrack(
                id = workingProject.videoTracks.size + 1,
                name = "Layer ${workingProject.videoTracks.size + 1}",
                isOverlay = true,
            )
            workingProject = workingProject.addVideoTrack(newTrack)
            targetTrackId = newTrack.id
        }"""
new2="""        if (targetTrackId == null && workingProject.baseVideoTrack != null) {
            val newTrack = VideoTrack(
                id = workingProject.videoTracks.size + 1,
                name = "Layer ${workingProject.videoTracks.size + 1}",
                isOverlay = true,
            )
            workingProject = workingProject.addVideoTrack(newTrack)
            targetTrackId = newTrack.id
        }"""
if old2 in s: s=s.replace(old2,new2,1)
p.write_text(s)

# Resolve the newly-created base track when the first picture is imported.
p=Path("videomator/app/src/main/java/org/videomator/presentation/screen/editor/EditorViewModel.kt")
s=p.read_text()
old="""        result.onSuccess { updated ->
            val trackAfter = updated.findVideoTrack(targetTrackId)
            val newClip = trackAfter?.clips?.lastOrNull()"""
new="""        result.onSuccess { updated ->
            val resolvedTrackId = targetTrackId ?: updated.baseVideoTrack?.id
            val trackAfter = resolvedTrackId?.let { updated.findVideoTrack(it) }
            val newClip = trackAfter?.clips?.lastOrNull()"""
if old in s: s=s.replace(old,new,1)
old2="""            if (placeAt != null) {
                _selectedVideoDropPoint.value = null
            }"""
new2="""            if (placeAt != null) {
                _selectedVideoDropPoint.value = null
            }
            if (resolvedTrackId != null) {
                _selectedVideoTrackId.value = resolvedTrackId
            }"""
if old2 in s: s=s.replace(old2,new2,1)
p.write_text(s)
