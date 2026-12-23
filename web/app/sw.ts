/**
 * Service Worker for NurseDeck PWA.
 * 
 * Cache strategy:
 * - /d/* HTML and dashboard data reads: NetworkFirst
 * - Static assets: StaleWhileRevalidate
 * 
 * Only active in production.
 */

import { Serwist } from "serwist";

const serwist = new Serwist({
    cacheId: "nursedeck",
    runtimeCaching: [
        {
            urlPattern: /^https:\/\/cdn\..jsdelivr\.net\/npm\/.+$/,
            handler: "StaleWhileRevalidate",
            options: {
                cacheName: "static-vendor",
                expiration: {
                    maxEntries: 10,
                    maxAgeSeconds: 60 * 60 * 24 * 365,
                },
            },
        },
        {
            urlPattern: ({ request, url }: { request: Request; url: URL }) => {
                return request.mode === "navigate" && url.pathname.startsWith("/d/");
            },
            handler: "NetworkFirst",
            options: {
                cacheName: "dashboard-pages",
                expiration: {
                    maxEntries: 50,
                    maxAgeSeconds: 60 * 60,
                },
                networkTimeoutSeconds: 10,
            },
        },
        {
            urlPattern: ({ request, url }: { request: Request; url: URL }) => {
                return url.pathname === "/api/documents" || url.pathname.startsWith("/api/documents/");
            },
            handler: "NetworkFirst",
            options: {
                cacheName: "dashboard-data",
                expiration: {
                    maxEntries: 100,
                    maxAgeSeconds: 60 * 5,
                },
                networkTimeoutSeconds: 10,
            },
        },
        {
            urlPattern: ({ request }: { request: Request }) => {
                return ["image", "style", "script", "font"].includes(request.destination);
            },
            handler: "StaleWhileRevalidate",
            options: {
                cacheName: "static-assets",
                expiration: {
                    maxEntries: 200,
                    maxAgeSeconds: 60 * 60 * 24 * 30,
                },
            },
        },
    ],
    globalScripts: false,
    globalScriptsSequence: false,
    skipWaiting: true,
    clientsClaim: true,
});