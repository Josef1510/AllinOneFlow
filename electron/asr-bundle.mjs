import { execFileSync } from 'node:child_process';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));

export function packageSpeechWorker(context) {
  const arch = ['ia32', 'x64', 'armv7l', 'arm64', 'universal'][context.arch];
  const build = join(root, 'build', 'asr-' + arch);
  const platform = context.electronPlatformName;
  const options = [];
  if (platform === 'darwin' || platform === 'mas') {
    options.push('-DCMAKE_OSX_ARCHITECTURES=' + (arch === 'x64' ? 'x86_64' : arch));
    // ggml otherwise probes the host CPU (-mcpu=native), which Apple clang
    // rejects when an Intel runner cross-compiles the arm64 helper.
    if (arch === 'arm64') {
      options.push('-DGGML_NATIVE=OFF', '-DGGML_CPU_ARM_ARCH=armv8.2-a+fp16+dotprod+i8mm');
    }
  } else if (platform === 'win32') {
    options.push('-A', arch === 'arm64' ? 'ARM64' : 'x64');
    // MSVC on ARM only builds ggml with its native feature set enabled.
    if (arch === 'arm64') options.push('-DGGML_NATIVE=ON');
  }
  const cmake = (...args) => execFileSync('cmake', args, { stdio: 'inherit' });
  cmake(
    '-S',
    resolve(root, '../native/speech-recognition'),
    '-B',
    build,
    '-DCMAKE_BUILD_TYPE=Release',
    ...options,
  );
  cmake('--build', build, '--config', 'Release', '--target', 'vs-asr', '--parallel', '4');
  const resources = context.packager.getResourcesDir(context.appOutDir);
  cmake(
    '--install',
    build,
    '--config',
    'Release',
    '--component',
    'VoiceStudioAsr',
    '--prefix',
    join(resources, 'tools/asr'),
  );
}
