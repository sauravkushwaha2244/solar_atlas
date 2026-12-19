"""Run Surya Evidence and the web app together on Windows."""
import json
import os
from pathlib import Path
import subprocess
from time import monotonic, sleep
from urllib.request import urlopen

from server import ThreadingHTTPServer, Web


def main():
    local = Path(os.environ['LOCALAPPDATA'])
    models = Path(__file__).resolve().parent / 'models'
    runtime = local / 'Programs/Ollama/lib/ollama'
    server = runtime / 'llama-server.exe'
    base = models / 'qwen3-4b-Q4_K_M.gguf'
    if not base.is_file():
        base = local / 'surya-atlas-model' / base.name
    adapter = models / 'surya-evidence-r16.gguf'
    for path in (server, base, adapter):
        if not path.is_file():
            raise SystemExit(f'Missing {path}')

    env = os.environ.copy()
    cuda = runtime / 'cuda_v12'
    if (cuda / 'ggml-cuda.dll').is_file():
        env['GGML_BACKEND_PATH'] = str(cuda / 'ggml-cuda.dll')
        env['PATH'] = str(cuda) + os.pathsep + env['PATH']
    endpoint = 'http://127.0.0.1:8091'
    os.environ.update(SOLAR_MODEL='surya-evidence', SOLAR_LLM_URL=endpoint + '/v1/chat/completions')
    command = [server, '-m', base, '--lora', adapter, '--alias', 'surya-evidence,local',
               '--host', '127.0.0.1', '--port', '8091', '-c', '4096', '-ngl', '99',
               '-np', '1', '--reasoning', 'off']
    with ThreadingHTTPServer(('127.0.0.1', 3000), Web) as app:
        model = subprocess.Popen(command, env=env)
        try:
            deadline = monotonic() + 120
            while model.poll() is None and monotonic() < deadline:
                try:
                    with urlopen(endpoint + '/lora-adapters', timeout=2) as response:
                        active = json.load(response)
                except OSError:
                    sleep(.5)
                    continue
                if len(active) != 1 or Path(active[0]['path']) != adapter or active[0]['scale'] != 1:
                    raise SystemExit('Unexpected adapter on port 8091.')
                break
            else:
                raise SystemExit('Model failed to start. Check port 8091 and GPU memory.')
            print('Surya Evidence is ready at http://127.0.0.1:3000', flush=True)
            app.timeout = 1
            while model.poll() is None:
                app.handle_request()
            raise SystemExit('Model server stopped.')
        except KeyboardInterrupt:
            pass
        finally:
            if model.poll() is None:
                model.terminate()
            model.wait()


if __name__ == '__main__':
    main()
