'use strict';

const { randomUUID } = require('node:crypto');
const { createConnection } = require('node:net');
const { app, BrowserWindow, session } = require('electron');
const { configureBrowser, protectContext, verifyProxy } = require('./electron_policy.cjs');

const profile = app.commandLine.getSwitchValue('realm-browser-profile');
if (!profile) throw new Error('Expected an isolated Browser Pilot profile.');
const denyRelay = app.commandLine.getSwitchValue('proxy-server');
verifyProxy(denyRelay, app.commandLine.getSwitchValue('proxy-bypass-list'));
configureBrowser(profile);
const contexts = new Map();
const windows = new Map();
const attached = new Map();
const useOffscreen = true;
if (process.platform === 'linux') app.disableHardwareAcceleration();
const frameLimit = 8 * 1024 * 1024;
const forwardedEvents = new Set(['Page.screencastFrame', 'Page.frameNavigated', 'Page.navigatedWithinDocument', 'Page.loadEventFired']);
let output;
let pending = Buffer.alloc(0);
let createdContexts = 0;
let preparingContexts = 0;

function write(message) {
  const data = JSON.stringify(message) + '\0';
  if (Buffer.byteLength(data) + output.writableLength > frameLimit) return app.exit(1);
  output.write(data);
}

function closeTarget(id) {
  const pane = windows.get(id);
  if (!pane) return false;
  windows.delete(id);
  attached.delete(id);
  if (!pane.window.isDestroyed()) pane.window.destroy();
  return true;
}

async function retireContext(context) {
  context.webRequest.onBeforeRequest((_details, callback) => callback({ cancel: true }));
  await context.setProxy({ mode: 'fixed_servers', proxyRules: denyRelay, proxyBypassRules: '<-loopback>' });
  await context.closeAllConnections();
  await context.clearStorageData();
}

async function browserCommand(method, params) {
  switch (method) {
    case 'Browser.getVersion':
      return { product: 'REALM Electron/' + process.versions.electron };
    case 'Target.createBrowserContext': {
      if (contexts.size + preparingContexts >= 32) throw new Error('Close a browser tab before creating another protected context.');
      if (createdContexts >= 128) throw new Error('Close the Browser Pilot session before opening more private or development tabs.');
      const id = randomUUID();
      const browserSession = session.fromPartition('realm-' + id, { cache: false });
      createdContexts += 1;
      preparingContexts += 1;
      try {
        await protectContext(browserSession, params.proxyServer, params.proxyBypassList);
        contexts.set(id, browserSession);
        return { browserContextId: id };
      } catch (error) {
        await retireContext(browserSession);
        throw error;
      } finally {
        preparingContexts -= 1;
      }
    }
    case 'Target.createTarget': {
      const context = contexts.get(params.browserContextId);
      if (!context || params.url !== 'about:blank') throw new Error('Open a blank target in a protected context.');
      if (windows.size >= 64) throw new Error('Close a browser tab before opening another.');
      const window = new BrowserWindow({
        show: false, width: 1280, height: 800,
        webPreferences: {
          session: context, sandbox: true, contextIsolation: true, nodeIntegration: false,
          webSecurity: true, offscreen: useOffscreen,
        },
      });
      if (window.webContents.isOffscreen()) window.webContents.setFrameRate(24);
      const id = String(window.id);
      windows.set(id, { window, context: params.browserContextId });
      window.once('closed', () => { windows.delete(id); attached.delete(id); });
      try { await window.loadURL('about:blank'); }
      catch (error) { closeTarget(id); throw error; }
      return { targetId: id };
    }
    case 'Target.attachToTarget': {
      const id = params.targetId;
      const pane = windows.get(id);
      if (!pane) throw new Error('Browser tab is closed.');
      if (!attached.has(id)) {
        const debuggerApi = pane.window.webContents.debugger;
        debuggerApi.attach('1.3');
        attached.set(id, pane.window);
        debuggerApi.on('message', (_event, event, details) => {
          if (forwardedEvents.has(event)) write({ method: event, params: details, sessionId: id });
        });
      }
      return { sessionId: id };
    }
    case 'Target.closeTarget':
      return { success: closeTarget(params.targetId) };
    case 'Target.disposeBrowserContext': {
      const id = params.browserContextId;
      const context = contexts.get(id);
      if (context) {
        contexts.delete(id);
        for (const [target, pane] of windows) if (pane.context === id) closeTarget(target);
        await retireContext(context);
      }
      return {};
    }
    default:
      throw new Error('Unsupported browser control command.');
  }
}

function canonicalOrigin(raw) {
  if (typeof raw !== 'string') return '';
  const clean = raw.trim();
  if (!clean || /[\x00-\x1f\x7f\s]/.test(clean)) return '';
  try {
    const parsed = new URL(clean);
    if ((parsed.protocol !== 'http:' && parsed.protocol !== 'https:') || parsed.username || parsed.password) return '';
    const host = parsed.hostname.toLowerCase().replace(/\.$/, '');
    if (!host || host === '0.0.0.0' || host === '::' || host === '[::]') return '';
    const isDefault = (parsed.protocol === 'https:' && parsed.port === '443') || (parsed.protocol === 'http:' && parsed.port === '80');
    return parsed.protocol + '//' + host + (parsed.port && !isDefault ? ':' + parsed.port : '');
  } catch {
    return '';
  }
}

async function pageCommand(window, method, params) {
  if (method === 'Browser.getWindowForTarget') return { windowId: window.id, bounds: window.getContentBounds() };
  if (method === 'Browser.setWindowBounds') {
    if (window.id !== params.windowId) throw new Error('Invalid browser window.');
    const { width, height } = params.bounds;
    window.setContentSize(Math.min(4096, Math.max(280, width)), Math.min(4096, Math.max(240, height)));
    return {};
  }
  const contents = window.webContents;
  if (method === 'Realm.getPageMeta') {
    return {
      url: contents.getURL() || '',
      title: contents.getTitle() || '',
      origin: contents.mainFrame?.origin || '',
      loading: contents.isLoading(),
    };
  }
  if (method === 'Realm.autofillOrigin') {
    const expected = canonicalOrigin(params.expectedOrigin);
    const liveUrl = contents.getURL() || '';
    const liveOrigin = canonicalOrigin(liveUrl);
    const frameOrigin = contents.mainFrame ? canonicalOrigin(contents.mainFrame.origin || '') : '';
    if (!contents.mainFrame || !expected || !liveOrigin || liveOrigin !== expected || frameOrigin !== expected) {
      return { status: 'origin_mismatch', url: liveUrl };
    }
    if (typeof params.script !== 'string' || !params.script) throw new Error('Missing autofill script.');
    const tree = await contents.debugger.sendCommand('Page.getFrameTree');
    const frameId = tree?.frameTree?.frame?.id;
    const frameUrl = tree?.frameTree?.frame?.url || '';
    if (!frameId || canonicalOrigin(frameUrl) !== expected) {
      return { status: 'origin_mismatch', url: liveUrl };
    }
    const world = await contents.debugger.sendCommand('Page.createIsolatedWorld', {
      frameId,
      worldName: 'realm-vault-autofill',
      grantUniveralAccess: false,
    });
    const evalRes = await contents.debugger.sendCommand('Runtime.evaluate', {
      expression: params.script,
      contextId: world.executionContextId,
      returnByValue: true,
      userGesture: true,
    });
    if (evalRes?.exceptionDetails) throw new Error('Isolated autofill evaluation failed.');
    const outcome = evalRes?.result?.value;
    return { status: typeof outcome === 'string' ? outcome : '', url: liveUrl };
  }
  if (method === 'Page.navigate' && typeof params.url === 'string' &&
      !/^https?:\/\//i.test(params.url) && params.url !== 'about:blank') {
    throw new Error('Browser Pilot accepts web URLs.');
  }
  if (method === 'Page.startScreencast') contents.setBackgroundThrottling(false);
  try {
    return await contents.debugger.sendCommand(method, params);
  } catch (error) {
    if (method === 'Page.startScreencast' && !contents.isDestroyed()) contents.setBackgroundThrottling(true);
    throw error;
  } finally {
    if (method === 'Page.stopScreencast' && !contents.isDestroyed()) contents.setBackgroundThrottling(true);
  }
}

async function handle(frame) {
  let msg;
  try {
    msg = JSON.parse(frame);
    if (!Number.isSafeInteger(msg.id) || typeof msg.method !== 'string') throw new Error('Invalid browser command.');
    const args = msg.params || {};
    let result;
    if (msg.sessionId) {
      const target = attached.get(msg.sessionId);
      if (!target) throw new Error('Browser target is closed.');
      result = await pageCommand(target, msg.method, args);
    } else {
      result = await browserCommand(msg.method, args);
    }
    write({ id: msg.id, result });
  } catch (error) {
    if (msg && Number.isSafeInteger(msg.id)) write({ id: msg.id, error: { message: error.message } });
    else app.exit(1);
  }
}

app.on('window-all-closed', () => {});
app.whenReady().then(() => {
  let input;
  if (process.platform === 'win32') {
    const pipe = app.commandLine.getSwitchValue('realm-browser-control');
    const prefix = '\\\\.\\pipe\\realm-browser-';
    if (!pipe.startsWith(prefix) || !/^[a-f0-9]{32}$/.test(pipe.slice(prefix.length))) return app.exit(1);
    input = output = createConnection(pipe);
  } else {
    input = process.stdin;
    output = process.stdout;
    output.on('error', () => app.exit(1));
  }
  input.on('end', () => app.exit(0));
  input.on('error', () => app.exit(1));
  input.on('data', data => {
    pending = Buffer.concat([pending, data]);
    let delimiter;
    while ((delimiter = pending.indexOf(0)) >= 0) {
      if (delimiter > frameLimit) return app.exit(1);
      const frame = pending.subarray(0, delimiter).toString('utf8');
      pending = pending.subarray(delimiter + 1);
      if (frame) void handle(frame);
    }
    if (pending.length > frameLimit) app.exit(1);
  });
}).catch(() => app.exit(1));
