import { useEffect } from "react";
import { useItineraryStore } from "../store/itineraryStore";
import { ItineraryCard } from "../components/a2ui/catalog/ItineraryCard";
import { ItineraryMapView } from "../components/a2ui/catalog/ItineraryMapView";
interface Props { tripId: number; }
export function ItineraryPage({ tripId }: Props) {
  const days = useItineraryStore((s) => s.days);
  const activeDayIndex = useItineraryStore((s) => s.activeDayIndex);
  const isLoading = useItineraryStore((s) => s.isLoading);
  const fetchItinerary = useItineraryStore((s) => s.fetchItinerary);
  const setActiveDay = useItineraryStore((s) => s.setActiveDay);
  useEffect(() => { fetchItinerary(tripId); }, [tripId]);
  if (isLoading) return <div style={{ textAlign: "center", padding: 40 }}>加载行程中...</div>;
  if (days.length === 0) return <div style={{ textAlign: "center", padding: 40 }}>暂无行程数据</div>;
  const mapDays = days.map((d) => ({ day: d.day_index, date: d.date ?? "", waypoints: d.content.waypoints ?? [] }));
  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: 24 }}>
      <h1>我的旅行行程</h1>
      <ItineraryMapView days={mapDays} activeDayIndex={activeDayIndex} />
      <div style={{ display: "flex", gap: 8, margin: "16px 0", flexWrap: "wrap" }}>
        {days.map((d) => (
          <button key={d.day_index} onClick={() => setActiveDay(d.day_index)} style={{
            padding: "6px 16px", borderRadius: 20,
            background: activeDayIndex === d.day_index ? "#1677ff" : "#f0f0f0",
            color: activeDayIndex === d.day_index ? "#fff" : "#333",
            border: "none", cursor: "pointer",
          }}>第 {d.day_index} 天</button>
        ))}
      </div>
      {days.map((d) => (
        <ItineraryCard key={d.id} day={d.day_index} date={d.date ?? ""}
          waypoints={d.content.waypoints ?? []} schedule={d.content.schedule}
          meals={d.content.meals} accommodation={d.content.accommodation} tips={d.content.tips} />
      ))}
    </div>
  );
}
