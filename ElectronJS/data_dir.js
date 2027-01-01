"use strict";

const fs = require("fs");
const path = require("path");

// Default configuration written on first launch. Keep the fields in sync with
// what the Electron GUI and the execution stage read from config.json.
function createDefaultConfig() {
  return {
    webserver_address: "http://localhost",
    webserver_port: 8074,
    user_data_folder: "./user_data",
    debug: false,
    lang: "-",
    copyright: 0,
    sys_arch: require("os").arch(),
    mysql_config_path: "./mysql_config.json",
    absolute_user_data_folder:
      "D:\\Document\\Projects\\EasySpider\\ElectronJS\\user_data",
  };
}

// Create the mutable layout inside `dir`: tasks/, execution_instances/ and a
// default config.json when none exists yet. Throws when the directory cannot
// be written.
function prepareDataDir(dir) {
  fs.mkdirSync(path.join(dir, "tasks"), {recursive: true});
  fs.mkdirSync(path.join(dir, "execution_instances"), {recursive: true});
  const configPath = path.join(dir, "config.json");
  if (!fs.existsSync(configPath)) {
    fs.writeFileSync(configPath, JSON.stringify(createDefaultConfig()));
  }
}

// Pick the default data directory for the current platform. On macOS, never use
// the packaged app's directory for mutable data: Gatekeeper may launch the app
// through App Translocation, where that path points into a temporary private
// directory, while Electron's userData path is stable across normal launches
// and security approval flows. Windows and Linux packaged builds keep the
// historical portable-root behaviour; development runs use the module folder.
function defaultDataDir({isPackaged, platform, resourcesPath, dirname, userDataDir}) {
  if (isPackaged && platform === "darwin") return userDataDir;
  if (isPackaged) return path.resolve(resourcesPath, "../..");
  return dirname;
}

// Resolve the directory that holds config.json, tasks/ and execution_instances/.
// Try `defaultDir` first; when it is not writable (for example an install under
// Program Files), fall back to `fallbackDir` (Electron's userData directory)
// instead of crashing at startup (#718). Rethrows the original error when
// neither directory is usable.
function resolveDataDir({defaultDir, fallbackDir}) {
  try {
    prepareDataDir(defaultDir);
    return defaultDir;
  } catch (err) {
    if (!fallbackDir || fallbackDir === defaultDir) throw err;
    console.error(
      `Cannot write to data directory ${defaultDir} (${err.message}); ` +
      `falling back to ${fallbackDir}`
    );
    prepareDataDir(fallbackDir);
    return fallbackDir;
  }
}

module.exports = {
  createDefaultConfig,
  defaultDataDir,
  prepareDataDir,
  resolveDataDir,
};
