import { useChatStore } from "../../../store/chatStore";

interface Props {
  label: string;
  field: string;
  min?: number;
  max?: number;
  step?: number;
}

export function BudgetSlider({ label, field, min = 1000, max = 50000, step = 500 }: Props) {
  const formValues = useChatStore((s) => s.formValues);
  const setFormValue = useChatStore((s) => s.setFormValue);
  const value = (formValues[field] as number) ?? min;
  return (
    <div className="form-field">
      <label>{label}：¥{value.toLocaleString()}</label>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => setFormValue(field, Number(e.target.value))}
        style={{ width: "100%" }}
      />
    </div>
  );
}
