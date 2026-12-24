const STATUS_CLASS_MAP = {
  "Not Started": "badge badge-neutral",
  "In Progress": "badge badge-warning",
  Completed: "badge badge-success",
  Beginner: "badge badge-success",
  Intermediate: "badge badge-warning",
  Advanced: "badge badge-danger",
};

export default function StatusBadge({ label }) {
  const className = STATUS_CLASS_MAP[label] || "badge badge-neutral";
  return <span className={className}>{label}</span>;
}
