import { useEffect, useRef } from "react";
interface Waypoint { name: string; lng: number; lat: number; type: string; }
interface DayRoute { day: number; date: string; waypoints: Waypoint[]; }
interface Props { days: DayRoute[]; activeDayIndex: number; }
declare const AMap: any;
const TYPE_COLOR: Record<string, string> = {
  attraction: "#1677ff", food: "#fa8c16", hotel: "#52c41a", transport: "#8c8c8c",
};
export function ItineraryMapView({ days, activeDayIndex }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<any>(null);
  useEffect(() => {
    if (!containerRef.current || typeof AMap === "undefined") return;
    mapRef.current = new AMap.Map(containerRef.current, { zoom: 12, center: [100.158, 25.689] });
    return () => mapRef.current?.destroy();
  }, []);
  useEffect(() => {
    const map = mapRef.current;
    if (!map || typeof AMap === "undefined") return;
    map.clearMap();
    const activeDay = days.find((d) => d.day === activeDayIndex);
    if (!activeDay || activeDay.waypoints.length === 0) return;
    const path = activeDay.waypoints.map((wp) => [wp.lng, wp.lat]);
    new AMap.Polyline({ path, strokeColor: "#1677ff", strokeWeight: 4, strokeOpacity: 0.8, map });
    activeDay.waypoints.forEach((wp, idx) => {
      new AMap.Marker({
        position: [wp.lng, wp.lat], title: wp.name, map,
        label: { content: `<div style="background:${TYPE_COLOR[wp.type] ?? "#1677ff"};color:#fff;padding:2px 8px;border-radius:10px;font-size:12px;white-space:nowrap;">${idx + 1}. ${wp.name}</div>`, offset: new AMap.Pixel(0, -30) },
      });
    });
    map.setFitView();
  }, [days, activeDayIndex]);
  return <div ref={containerRef} style={{ width: "100%", height: 400, borderRadius: 12, overflow: "hidden" }} />;
}
