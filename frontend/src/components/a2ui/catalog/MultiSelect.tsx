import { useChatStore } from "../../../store/chatStore";

interface Option {
  value: string;
  label: string;
}

interface Props {
  label: string;
  field: string;
  options: Option[];
}

export function MultiSelect({ label, field, options }: Props) {
  const formValues = useChatStore((s) => s.formValues);
  const setFormValue = useChatStore((s) => s.setFormValue);
  const selected = (formValues[field] as string[]) ?? [];

  const toggle = (val: string) => {
    setFormValue(
      field,
      selected.includes(val) ? selected.filter((v) => v !== val) : [...selected, val]
    );
  };

  return (
    <div className="form-field">
      <label>{label}</label>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        {options.map((opt) => (
          <button
            key={opt.value}
            onClick={() => toggle(opt.value)}
            style={{
              padding: "4px 12px",
              borderRadius: 16,
              background: selected.includes(opt.value) ? "#1677ff" : "#f0f0f0",
              color: selected.includes(opt.value) ? "#fff" : "#333",
              border: "none",
              cursor: "pointer",
            }}
          >
            {opt.label}
          </button>
        ))}
      </div>
    </div>
  );
}
