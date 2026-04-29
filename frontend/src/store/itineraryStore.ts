import { create } from "zustand";
import client from "../api/client";
interface Waypoint { name: string; lng: number; lat: number; type: string; }
interface DayContent {
  day: number; date: string; waypoints: Waypoint[];
  schedule: { morning: string; afternoon: string; evening: string };
  meals?: { breakfast: string; lunch: string; dinner: string };
  accommodation?: string; tips?: string;
}
interface ItineraryDay { id: number; day_index: number; date: string | null; content: DayContent; }
interface ItineraryState {
  days: ItineraryDay[]; activeDayIndex: number; isLoading: boolean;
  fetchItinerary: (tripId: number) => Promise<void>;
  setActiveDay: (dayIndex: number) => void;
  applyA2UIUpdates: (updates: Array<{ id: string; type: string; props: Record<string, unknown> }>) => void;
}
export const useItineraryStore = create<ItineraryState>((set, get) => ({
  days: [], activeDayIndex: 1, isLoading: false,
  fetchItinerary: async (tripId: number) => {
    set({ isLoading: true });
    const { data } = await client.get(`/api/trips/${tripId}/itinerary`);
    set({ days: data, isLoading: false, activeDayIndex: data[0]?.day_index ?? 1 });
  },
  setActiveDay: (dayIndex) => set({ activeDayIndex: dayIndex }),
  applyA2UIUpdates: (updates) => {
    const { days } = get();
    const updatedDays = days.map((day) => {
      const update = updates.find((u) => u.id === `day-${day.day_index}`);
      if (!update) return day;
      return { ...day, content: { ...day.content, ...(update.props as Partial<DayContent>) } };
    });
    set({ days: updatedDays });
  },
}));
