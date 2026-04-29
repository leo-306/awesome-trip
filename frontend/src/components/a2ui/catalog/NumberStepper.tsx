import { useChatStore } from "../../../store/chatStore";

interface Props {
  label: string;
  field: string;
  min?: number;
  max?: number;
}

export function NumberStepper({ label, field, min = 1, max = 20 }: Props) {
  const formValues = useChatStore((s) => s.formValues);
  const setFormValue = useChatStore((s) => s.setFormValue);
  const value = (formValues[field] as number) ?? min;
  return (
    <div className="form-field">
      <label>{label}</label>
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <button onClick={() => setFormValue(field, Math.max(min, value - 1))}>−</button>
        <span>{value}</span>
        <button onClick={() => setFormValue(field, Math.min(max, value + 1))}>+</button>
      </div>
    </div>
  );
}
