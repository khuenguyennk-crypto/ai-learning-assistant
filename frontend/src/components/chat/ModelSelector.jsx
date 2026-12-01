export const DEFAULT_MODEL = "gpt-5-mini";

const MODELS = [
    { value: "gpt-5-mini", label: "GPT-5 mini (nhanh)" },
    { value: "gpt-5", label: "GPT-5 (thông minh)" },
];

function ModelSelector({ value, onChange, disabled = false }) {
    return (
        <select
            className="form-select form-select-sm model-select"
            value={value}
            disabled={disabled}
            onChange={(e) => onChange(e.target.value)}
            aria-label="Chọn model"
        >
            {MODELS.map((m) => (
                <option key={m.value} value={m.value}>{m.label}</option>
            ))}
        </select>
    );
}

export default ModelSelector;
