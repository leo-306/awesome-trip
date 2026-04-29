import { useChatStore } from "../../../store/chatStore";

interface Props {
  label: string;
  placeholder?: string;
  field: string;
}

export function LocationInput({ label, placeholder, field }: Props) {
  const formValues = useChatStore((s) => s.formValues);
  const setFormValue = useChatStore((s) => s.setFormValue);
  return (
    <div className="form-field">
      <label>{label}</label>
      <input
        type="text"
        placeholder={placeholder ?? `请输入${label}`}
        value={(formValues[field] as string) ?? ""}
        onChange={(e) => setFormValue(field, e.target.value)}
      />
    </div>
  );
}
