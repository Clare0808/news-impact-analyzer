import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const frontendRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const projectRoot = path.resolve(frontendRoot, '..');
const pythonPath = path.join(
  projectRoot,
  'backend',
  '.venv',
  process.platform === 'win32' ? 'Scripts' : 'bin',
  process.platform === 'win32' ? 'python.exe' : 'python',
);
const vitePath = path.join(frontendRoot, 'node_modules', 'vite', 'bin', 'vite.js');
const backendHealthUrl = 'http://127.0.0.1:8000/api/health';
const children = [];
let shuttingDown = false;

function stopChildren(exitCode = 0) {
  if (shuttingDown) return;
  shuttingDown = true;
  process.exitCode = exitCode;
  for (const child of children) {
    if (child.exitCode === null && child.signalCode === null) child.kill();
  }
}

function launch(label, executable, args, cwd) {
  const child = spawn(executable, args, { cwd, stdio: 'inherit', windowsHide: true });
  children.push(child);
  child.on('error', (error) => {
    console.error(`[${label}] 無法啟動：${error.message}`);
    stopChildren(1);
  });
  child.on('exit', (code, signal) => {
    if (shuttingDown) return;
    const status = code ?? (signal ? 1 : 0);
    console.error(`[${label}] 已停止（${signal ?? `exit ${status}`}），關閉其他服務。`);
    stopChildren(status || 1);
  });
  return child;
}

async function backendIsHealthy() {
  try {
    const response = await fetch(backendHealthUrl, { signal: AbortSignal.timeout(1_000) });
    if (!response.ok) return false;
    const body = await response.json();
    return body.status === 'ok';
  } catch {
    return false;
  }
}

async function waitForBackend(child, timeoutMs = 30_000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (child.exitCode !== null || child.signalCode !== null) {
      throw new Error('後端程序已停止，請查看上方啟動訊息。');
    }
    if (await backendIsHealthy()) return;
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error('後端在 30 秒內未通過健康檢查，請確認 backend/.env 與啟動訊息。');
}

process.on('SIGINT', () => stopChildren(0));
process.on('SIGTERM', () => stopChildren(0));

if (!existsSync(vitePath)) {
  console.error('找不到前端依賴，請先在 frontend/ 執行 npm ci。');
  process.exitCode = 1;
} else {
  try {
    if (await backendIsHealthy()) {
      console.log('後端已在運作，直接重用 http://127.0.0.1:8000。');
    } else {
      if (!existsSync(pythonPath)) {
        throw new Error('找不到 backend/.venv，請先建立後端 Python 虛擬環境。');
      }
      console.log('啟動 FastAPI 後端…');
      const backend = launch(
        'backend',
        pythonPath,
        ['-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8000'],
        projectRoot,
      );
      await waitForBackend(backend);
      console.log('後端健康檢查通過。');
    }

    if (!shuttingDown) {
      console.log('啟動 Vite 前端…');
      launch('frontend', process.execPath, [vitePath, '--host', '127.0.0.1'], frontendRoot);
    }
  } catch (error) {
    console.error(error.message);
    stopChildren(1);
  }
}
