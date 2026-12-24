export default function ErrorBanner({ error, onRetry, onDismiss }) {
  if (!error) return null;
  const message =
    typeof error === "string" ? error : error.message || "An unexpected error occurred.";
  const code = typeof error === "object" ? error.code : null;

  return (
    <div className="alert alert-error" role="alert">
      <div className="alert-body">
        <strong>{code ? `Error (${code})` : "Error"}</strong>
        <p>{message}</p>
      </div>
      <div className="alert-actions">
        {onRetry && (
          <button type="button" className="btn btn-secondary btn-sm" onClick={onRetry}>
            Retry
          </button>
        )}
        {onDismiss && (
          <button type="button" className="btn btn-ghost btn-sm" onClick={onDismiss}>
            Dismiss
          </button>
        )}
      </div>
    </div>
  );
}
