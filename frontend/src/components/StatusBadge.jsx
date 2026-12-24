const VARIANT_MAP = {
  Completed: "badge-success",
  "In Progress": "badge-warning",
  "Not Started": "badge-neutral",
  Beginner: "badge-success",
  Intermediate: "badge-info",
  Advanced: "badge-danger",
};

export default function StatusBadge({ label, variant }) {
  const resolved = variant ? `badge-${variant}` : VARIANT_MAP[label] || "badge-neutral";
  return <span className={`badge ${resolved}`}>{label}</span>;
}
