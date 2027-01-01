#!/usr/bin/env node

// Regression test for issue #718: the Electron main process used to crash at
// startup with "EPERM: operation not permitted, open ...\config.json" when the
// portable install directory could not be written. The data directory now
// falls back to Electron's userData directory instead.
//
// Run with: node scripts/test_server_data_dir.js
//
// These tests only need plain Node; they do not load electron or express.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');

const repoRoot = path.resolve(__dirname, '..');
const {defaultDataDir, resolveDataDir} = require(path.join(repoRoot, 'ElectronJS', 'data_dir.js'));

function tempDir() {
  return fs.mkdtempSync(path.join(os.tmpdir(), 'easyspider-data-dir-'));
}

test('uses the writable directory and creates the data layout', () => {
  const defaultDir = tempDir();
  const fallbackDir = tempDir();

  const resolved = resolveDataDir({defaultDir, fallbackDir});

  assert.equal(resolved, defaultDir);
  assert.ok(fs.statSync(path.join(defaultDir, 'tasks')).isDirectory());
  assert.ok(fs.statSync(path.join(defaultDir, 'execution_instances')).isDirectory());
  const config = JSON.parse(fs.readFileSync(path.join(defaultDir, 'config.json'), 'utf8'));
  assert.equal(config.webserver_port, 8074);
  assert.equal(config.mysql_config_path, './mysql_config.json');
  assert.equal(fs.existsSync(path.join(fallbackDir, 'config.json')), false);

  fs.rmSync(defaultDir, {recursive: true, force: true});
  fs.rmSync(fallbackDir, {recursive: true, force: true});
});

test('keeps an existing config.json untouched', () => {
  const defaultDir = tempDir();
  const fallbackDir = tempDir();
  const existing = {webserver_port: 9000, lang: 'zh', debug: true};
  fs.writeFileSync(path.join(defaultDir, 'config.json'), JSON.stringify(existing));

  const resolved = resolveDataDir({defaultDir, fallbackDir});

  assert.equal(resolved, defaultDir);
  assert.deepEqual(
    JSON.parse(fs.readFileSync(path.join(defaultDir, 'config.json'), 'utf8')),
    existing,
  );

  fs.rmSync(defaultDir, {recursive: true, force: true});
  fs.rmSync(fallbackDir, {recursive: true, force: true});
});

test('falls back to the userData directory when the default is not writable', () => {
  const tmp = tempDir();
  // The parent of defaultDir is a regular file, so creating anything below it
  // fails on every platform (ENOTDIR).
  const blocker = path.join(tmp, 'blocked');
  fs.writeFileSync(blocker, '');
  const defaultDir = path.join(blocker, 'EasySpider Windows x64');
  const fallbackDir = path.join(tmp, 'userData');

  const resolved = resolveDataDir({defaultDir, fallbackDir});

  assert.equal(resolved, fallbackDir);
  assert.ok(fs.statSync(path.join(fallbackDir, 'tasks')).isDirectory());
  assert.ok(fs.statSync(path.join(fallbackDir, 'execution_instances')).isDirectory());
  const config = JSON.parse(fs.readFileSync(path.join(fallbackDir, 'config.json'), 'utf8'));
  assert.equal(config.webserver_port, 8074);

  fs.rmSync(tmp, {recursive: true, force: true});
});

test('throws when neither directory is usable', () => {
  const tmp = tempDir();
  const blocker = path.join(tmp, 'blocked');
  fs.writeFileSync(blocker, '');
  const defaultDir = path.join(blocker, 'EasySpider Windows x64');
  const fallbackDir = path.join(blocker, 'userData');

  assert.throws(() => resolveDataDir({defaultDir, fallbackDir}));

  fs.rmSync(tmp, {recursive: true, force: true});
});

test('throws without retrying when default and fallback are the same directory', () => {
  const tmp = tempDir();
  const blocker = path.join(tmp, 'blocked');
  fs.writeFileSync(blocker, '');
  const sameDir = path.join(blocker, 'userData');

  assert.throws(() => resolveDataDir({defaultDir: sameDir, fallbackDir: sameDir}));

  fs.rmSync(tmp, {recursive: true, force: true});
});

test('keeps an existing tasks directory and still writes the default config', () => {
  const defaultDir = tempDir();
  const fallbackDir = tempDir();
  fs.mkdirSync(path.join(defaultDir, 'tasks'));
  fs.writeFileSync(path.join(defaultDir, 'tasks', '1.json'), '{}');

  const resolved = resolveDataDir({defaultDir, fallbackDir});

  assert.equal(resolved, defaultDir);
  assert.equal(fs.readFileSync(path.join(defaultDir, 'tasks', '1.json'), 'utf8'), '{}');
  assert.equal(
    JSON.parse(fs.readFileSync(path.join(defaultDir, 'config.json'), 'utf8')).webserver_port,
    8074,
  );

  fs.rmSync(defaultDir, {recursive: true, force: true});
  fs.rmSync(fallbackDir, {recursive: true, force: true});
});

test('defaultDataDir keeps packaged macOS builds on the userData directory', () => {
  const userDataDir = path.join(path.sep, 'Users', 'someone', 'Library', 'Application Support', 'EasySpider');
  assert.equal(
    defaultDataDir({
      isPackaged: true,
      platform: 'darwin',
      resourcesPath: path.join(path.sep, 'Applications', 'EasySpider.app', 'Contents', 'Resources'),
      dirname: path.join(path.sep, 'Applications', 'EasySpider.app', 'Contents', 'Resources', 'app'),
      userDataDir,
    }),
    userDataDir,
  );
});

test('defaultDataDir uses the portable root for packaged Windows/Linux builds', () => {
  const resourcesPath = path.join(path.sep, 'opt', 'EasySpider', 'resources');
  assert.equal(
    defaultDataDir({
      isPackaged: true,
      platform: 'linux',
      resourcesPath,
      dirname: path.join(resourcesPath, 'app'),
      userDataDir: path.join(path.sep, 'home', 'someone', '.config', 'EasySpider'),
    }),
    path.resolve(resourcesPath, '..', '..'),
  );
});

test('defaultDataDir uses the module directory for development runs', () => {
  const dirname = path.join(path.sep, 'repo', 'ElectronJS');
  assert.equal(
    defaultDataDir({
      isPackaged: false,
      platform: 'win32',
      resourcesPath: path.join(path.sep, 'whatever'),
      dirname,
      userDataDir: path.join(path.sep, 'userData'),
    }),
    dirname,
  );
});
