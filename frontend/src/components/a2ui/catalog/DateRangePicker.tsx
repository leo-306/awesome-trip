import { useChatStore } from "../../../store/chatStore";

interface Props {
  label: string;
  startField: string;
  endField: string;
}

export function DateRangePicker({ label, startField, endField }: Props) {
  const formValues = useChatStore((s) => s.formValues);
  const setFormValue = useChatStore((s) => s.setFormValue);
  return (
    <div className="form-field">
      <label>{label}</label>
      <div style={{ display: "flex", gap: 8 }}>
        <input
          type="date"
          value={(formValues[startField] as string) ?? ""}
          onChange={(e) => setFormValue(startField, e.target.value)}
        />
        <span>→</span>
        <input
          type="date"
          value={(formValues[endField] as string) ?? ""}
          onChange={(e) => setFormValue(endField, e.target.value)}
        />
      </div>
    </div>
  );
}
