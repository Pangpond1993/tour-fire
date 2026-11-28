import { onRequestGet as __api_deals_js_onRequestGet } from "C:\\Users\\Lenovo\\Downloads\\tour-fire-v5\\fire-tour\\cloudflare\\functions\\api\\deals.js"
import { onRequestPost as __api_refresh_js_onRequestPost } from "C:\\Users\\Lenovo\\Downloads\\tour-fire-v5\\fire-tour\\cloudflare\\functions\\api\\refresh.js"
import { onRequest as __api_sources_js_onRequest } from "C:\\Users\\Lenovo\\Downloads\\tour-fire-v5\\fire-tour\\cloudflare\\functions\\api\\sources.js"

export const routes = [
    {
      routePath: "/api/deals",
      mountPath: "/api",
      method: "GET",
      middlewares: [],
      modules: [__api_deals_js_onRequestGet],
    },
  {
      routePath: "/api/refresh",
      mountPath: "/api",
      method: "POST",
      middlewares: [],
      modules: [__api_refresh_js_onRequestPost],
    },
  {
      routePath: "/api/sources",
      mountPath: "/api",
      method: "",
      middlewares: [],
      modules: [__api_sources_js_onRequest],
    },
  ]