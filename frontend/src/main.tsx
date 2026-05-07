import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

// 动态加载高德地图 JS SDK
const amapKey = import.meta.env.VITE_AMAP_JS_KEY ?? "";
if (amapKey) {
  const script = document.createElement("script");
  script.src = `https://webapi.amap.com/maps?v=2.0&key=${amapKey}&plugin=AMap.Polyline,AMap.Marker`;
  document.head.appendChild(script);
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
