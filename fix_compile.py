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
