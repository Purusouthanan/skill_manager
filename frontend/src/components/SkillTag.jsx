/**
 * Skill chip paired with an explicit text label (NFR-07 accessibility).
 */
export default function SkillTag({ name, variant = "neutral", source, onRemove }) {
  const variantLabel = {
    matched: "Matched",
    missing: "Missing",
    extra: "Extra",
    neutral: "",
  }[variant];

  return (
    <span className={`skill-tag skill-tag-${variant}`}>
      <span className="skill-tag-name">{name}</span>
      {variantLabel && <span className="skill-tag-label">({variantLabel})</span>}
      {source === "CourseCompletion" && (
        <span className="skill-tag-meta">Via Course</span>
      )}
      {onRemove && (
        <button
          type="button"
          className="skill-tag-remove"
          aria-label={`Remove skill ${name}`}
          onClick={onRemove}
        >
          ×
        </button>
      )}
    </span>
  );
}
