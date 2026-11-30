'use strict';

const path = require('node:path');
const { app } = require('electron');

function configureBrowser(profile) {
  app.enableSandbox();
  app.setPath('userData', path.resolve(profile));
  app.on('web-contents-created', (_event, contents) => {
    contents.setAudioMuted(true);
    contents.setWebRTCIPHandlingPolicy('disable_non_proxied_udp');
    if (contents.getWebRTCIPHandlingPolicy() !== 'disable_non_proxied_udp') app.exit(1);
    contents.setWindowOpenHandler(() => ({ action: 'deny' }));
    contents.on('will-attach-webview', event => event.preventDefault());
    contents.on('select-client-certificate', (event, _url, _list, callback) => {
      event.preventDefault();
      callback();
    });
    const restrict = (event, url) => {
      if (!/^https?:\/\//i.test(url) && url !== 'about:blank') event.preventDefault();
    };
    contents.on('will-frame-navigate', (event, details) => restrict(event, details?.url ?? event.url));
    contents.on('will-redirect', (event, url) => restrict(event, url ?? event.url));
  });
}

function verifyProxy(proxy, bypass) {
  const match = /^socks5:\/\/127\.0\.0\.1:([1-9]\d{0,4})$/.exec(proxy);
  if (!match || Number(match[1]) > 65535 || bypass !== '<-loopback>') {
    throw new Error('Expected an exact local REALM relay.');
  }
}

async function protectContext(context, proxy, bypass) {
  verifyProxy(proxy, bypass);
  await context.setProxy({ mode: 'fixed_servers', proxyRules: proxy, proxyBypassRules: bypass });
  context.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
  context.setPermissionCheckHandler(() => false);
  context.on('will-download', event => event.preventDefault());
  context.webRequest.onBeforeRequest((details, callback) => {
    callback({ cancel: !/^(?:https?|wss?|data|blob|about):/i.test(details.url) });
  });
}

module.exports = { configureBrowser, protectContext, verifyProxy };
