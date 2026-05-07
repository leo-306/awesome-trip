import React from "react";
import { LocationInput } from "./catalog/LocationInput";
import { DateRangePicker } from "./catalog/DateRangePicker";
import { NumberStepper } from "./catalog/NumberStepper";
import { BudgetSlider } from "./catalog/BudgetSlider";
import { MultiSelect } from "./catalog/MultiSelect";
import { ItineraryCard } from "./catalog/ItineraryCard";
import { ItineraryMapView } from "./catalog/ItineraryMapView";

const CATALOG: Record<string, React.ComponentType<Record<string, unknown>>> = {
  LocationInput: LocationInput as unknown as React.ComponentType<Record<string, unknown>>,
  DateRangePicker: DateRangePicker as unknown as React.ComponentType<Record<string, unknown>>,
  NumberStepper: NumberStepper as unknown as React.ComponentType<Record<string, unknown>>,
  BudgetSlider: BudgetSlider as unknown as React.ComponentType<Record<string, unknown>>,
  MultiSelect: MultiSelect as unknown as React.ComponentType<Record<string, unknown>>,
  ItineraryCard: ItineraryCard as unknown as React.ComponentType<Record<string, unknown>>,
  ItineraryMapView: ItineraryMapView as unknown as React.ComponentType<Record<string, unknown>>,
};

interface A2UIComponent {
  id: string;
  type: string;
  props: Record<string, unknown>;
}

interface Props {
  components: A2UIComponent[];
  onSubmit: () => void;
}

export function A2UIRenderer({ components, onSubmit }: Props) {
  return (
    <div className="a2ui-form">
      {components.map((comp) => {
        const Component = CATALOG[comp.type];
        if (!Component) {
          console.warn(`A2UI: unknown component type "${comp.type}"`);
          return null;
        }
        return <Component key={comp.id} {...comp.props} />;
      })}
      {components.length > 0 && (
        <button
          onClick={onSubmit}
          style={{
            marginTop: 16,
            padding: "8px 24px",
            background: "#1677ff",
            color: "#fff",
            border: "none",
            borderRadius: 6,
            cursor: "pointer",
            fontSize: 15,
          }}
        >
          下一步
        </button>
      )}
    </div>
  );
}
