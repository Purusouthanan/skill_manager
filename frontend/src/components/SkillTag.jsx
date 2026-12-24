export default function SkillTag({ name, variant = "neutral", meta, onRemove }) {
  return (
    <span className={`skill-tag skill-tag-${variant}`}>
      <span>{name}</span>
      {meta ? <span style={{ fontWeight: 400, opacity: 0.8 }}>({meta})</span> : null}
      {onRemove ? (
        <button
          type="button"
          className="skill-tag-remove"
          onClick={onRemove}
          aria-label={`Remove ${name}`}
          title={`Remove ${name}`}
        >
          ×
        </button>
      ) : null}
    </span>
  );
}
