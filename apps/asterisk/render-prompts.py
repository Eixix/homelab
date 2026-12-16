import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

from piper import PiperVoice


voice_directory = Path('/voice')
output = Path('/sounds')
output.mkdir()
voice = PiperVoice.load(voice_directory / 'de_DE-thorsten-high.onnx')

prompts = {path.stem: path.read_text(encoding='utf-8') for path in Path('/prompts').glob('*.txt')}
for digit, spoken in enumerate(('Null', 'Eins', 'Zwei', 'Drei', 'Vier', 'Fünf', 'Sechs', 'Sieben', 'Acht', 'Neun')):
    prompts[f'digit-{digit}'] = f'{spoken}.'
for character, spoken in json.loads((voice_directory / 'email-spelling.json').read_text(encoding='utf-8')).items():
    prompts[f'email-char-{ord(character)}'] = f'{spoken}.'

with TemporaryDirectory() as work:
    intermediate = Path(work) / 'prompt.wav'
    for name, spoken in prompts.items():
        with wave.open(str(intermediate), 'wb') as audio:
            voice.synthesize_wav(spoken, audio)
        subprocess.run(
            ['sox', str(intermediate), '-r', '8000', '-c', '1', '-b', '16', '-e', 'signed-integer',
             str(output / f'{name}.wav'), 'gain', '-n', '-3'],
            check=True,
        )
