from pathlib import Path

p=Path("videomator/app/src/main/java/org/videomator/data/engine/video/ParticleRenderer.kt")
s=p.read_text()
s=s.replace("0xff51afd7ed558ccdl", "0xff51afd7ed558ccdL")
p.write_text(s)

p=Path("videomator/app/src/main/java/org/videomator/presentation/screen/editor/EditorScreen.kt")
s=p.read_text()
s=s.replace('ParticleLayerDialog(initial=project.particleLayer,onDismiss={showParticleDialog=false},onApply={viewModel.setParticleLayer(it);showParticleDialog=false})',
            'ParticleLayerDialog(initial=ParticleLayer(),onDismiss={showParticleDialog=false},onApply={viewModel.setParticleLayer(it);showParticleDialog=false})')

if "private fun ParticleLayerDialog(" not in s:
    s += r'''
@Composable
private fun ParticleLayerDialog(
    initial: ParticleLayer,
    onDismiss: () -> Unit,
    onApply: (ParticleLayer) -> Unit
) {
    var enabled by remember { mutableStateOf(initial.enabled) }
    var type by remember { mutableStateOf(initial.type) }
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
                Text("Type: " + type)
                Slider(value = amount, onValueChange = { amount = it }, valueRange = 1f..120f)
                Text("Amount: " + amount.toInt())
                Slider(value = size, onValueChange = { size = it }, valueRange = 1f..8f)
                Text("Size: " + "%.1f".format(size))
                Slider(value = speed, onValueChange = { speed = it }, valueRange = 0f..3f)
                Text("Speed: " + "%.1f".format(speed))
                Slider(value = opacity, onValueChange = { opacity = it }, valueRange = 0f..1f)
                Text("Opacity: " + "%.2f".format(opacity))
                Slider(value = direction, onValueChange = { direction = it }, valueRange = 0f..360f)
                Text("Direction: " + direction.toInt() + "°")
                Slider(value = randomness, onValueChange = { randomness = it }, valueRange = 0f..1f)
                Text("Randomness: " + "%.2f".format(randomness))
            }
        },
        confirmButton = {
            TextButton(onClick = {
                onApply(
                    ParticleLayer(
                        enabled = enabled,
                        type = type,
                        amount = amount.toInt(),
                        size = size,
                        speed = speed,
                        opacity = opacity,
                        direction = direction,
                        randomness = randomness
                    )
                )
            }) { Text("Apply") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } }
    )
}
'''
p.write_text(s)
