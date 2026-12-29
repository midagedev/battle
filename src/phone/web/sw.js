"use strict";
// Shows that something waits. It keeps nothing but its words: no page, no answer of the server, and there is no "fetch" here at all.

importScripts("/said.js");

addEventListener("install", () => skipWaiting());
addEventListener("activate", event => event.waitUntil(clients.claim()));

// Whatever came, a notification has to be shown: Safari takes the permission away from a page that stays silent.
addEventListener("push", event => {
  event.waitUntil(registration.showNotification("battle", { body: t("Something needs you"), tag: "waiting", renotify: true, lang: battleLanguage }));
});

// The page finds out what it is, and goes there: this knows nothing.
addEventListener("notificationclick", event => {
  event.notification.close();
  event.waitUntil((async () => {
    const open = await clients.matchAll({ type: "window", includeUncontrolled: true });
    if (!open.length) return clients.openWindow("/#/next");
    open[0].postMessage("next");
    return open[0].focus();
  })());
});
