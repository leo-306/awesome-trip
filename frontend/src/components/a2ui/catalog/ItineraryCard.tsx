interface Waypoint {
  name: string; lng: number; lat: number; type: string;
}
interface Schedule {
  morning: string; afternoon: string; evening: string;
}
interface Meals {
  breakfast: string; lunch: string; dinner: string;
}
interface ItineraryCardProps {
  day: number; date: string; waypoints: Waypoint[]; schedule: Schedule;
  meals?: Meals; accommodation?: string; tips?: string;
}
const TYPE_ICON: Record<string, string> = {
  attraction: "🏛️", food: "🍜", hotel: "🏨", transport: "🚌",
};
export function ItineraryCard({ day, date, waypoints, schedule, meals, accommodation, tips }: ItineraryCardProps) {
  return (
    <div style={{ border: "1px solid #e8e8e8", borderRadius: 12, padding: 20, marginBottom: 16, background: "#fff", boxShadow: "0 2px 8px rgba(0,0,0,0.06)" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
        <h3 style={{ margin: 0, color: "#1677ff" }}>第 {day} 天</h3>
        <span style={{ color: "#888", fontSize: 14 }}>{date}</span>
      </div>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 12 }}>
        {waypoints.map((wp, i) => (
          <span key={i} style={{ padding: "2px 10px", borderRadius: 12, background: "#f0f7ff", color: "#1677ff", fontSize: 13 }}>
            {TYPE_ICON[wp.type] ?? "📍"} {wp.name}
          </span>
        ))}
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {schedule.morning && <div><span style={{ color: "#faad14" }}>🌅 上午</span> {schedule.morning}</div>}
        {schedule.afternoon && <div><span style={{ color: "#52c41a" }}>☀️ 下午</span> {schedule.afternoon}</div>}
        {schedule.evening && <div><span style={{ color: "#722ed1" }}>🌙 晚上</span> {schedule.evening}</div>}
      </div>
      {meals && (
        <div style={{ marginTop: 10, padding: "8px 12px", background: "#fafafa", borderRadius: 8, fontSize: 13 }}>
          🍳 {meals.breakfast} · 🍱 {meals.lunch} · 🍷 {meals.dinner}
        </div>
      )}
      {accommodation && <div style={{ marginTop: 8, fontSize: 13, color: "#555" }}>🏨 住宿：{accommodation}</div>}
      {tips && <div style={{ marginTop: 8, fontSize: 12, color: "#888", fontStyle: "italic" }}>💡 {tips}</div>}
    </div>
  );
}
