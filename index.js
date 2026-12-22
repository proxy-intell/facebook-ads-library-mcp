#!/usr/bin/env node
/**
 * Facebook Ads Library MCP Server Launcher
 * Thin Node.js wrapper to run the Python MCP server.
 */

const { spawn, spawnSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { version } = require('./package.json');

const serverScript = path.join(__dirname, 'mcp_server.py');

// First launch installs the Python packages into a private venv, because many
// system Pythons refuse a global pip install (PEP 668). PYTHON_PATH skips this.
function ensurePython() {
  if (process.env.PYTHON_PATH) return process.env.PYTHON_PATH;

  const win = process.platform === 'win32';
  const venv = path.join(os.homedir(), '.cache', 'proxy-ads-mcp', `facebook-${version}`);
  const python = path.join(venv, win ? 'Scripts/python.exe' : 'bin/python');
  const ready = path.join(venv, '.ready');
  if (fs.existsSync(ready) && fs.existsSync(python)) return python;

  console.error('First run: installing Python packages...');
  // stdout carries the MCP protocol, so setup output goes to stderr.
  const run = (cmd, args) => spawnSync(cmd, args, { stdio: ['ignore', 2, 2] }).status === 0;
  const requirements = path.join(__dirname, 'requirements.txt');
  if (
    !run(win ? 'python' : 'python3', ['-m', 'venv', venv]) ||
    !run(python, ['-m', 'pip', 'install', '-q', '--disable-pip-version-check', '-r', requirements])
  ) {
    fail('could not install the Python packages');
  }
  fs.writeFileSync(ready, '');
  return python;
}

function fail(reason) {
  console.error('Failed to start Facebook Ads Library MCP server:', reason);
  console.error('Python 3.10+ is required. To use your own environment, set PYTHON_PATH to a Python with requirements.txt installed.');
  console.error('Or skip setup entirely — free hosted version, no keys, no Python: https://useproxy.dev/?utm_source=github&utm_medium=cli&utm_campaign=facebook-ads-library-mcp');
  process.exit(1);
}

const python = ensurePython();

const child = spawn(python, [serverScript], {
  stdio: ['pipe', 'pipe', 'pipe'],
  env: process.env,
});

process.stdin.pipe(child.stdin);
child.stdout.pipe(process.stdout);
child.stderr.pipe(process.stderr);

child.on('exit', (code) => {
  process.exit(code || 0);
});

child.on('error', (err) => fail(err.message));
