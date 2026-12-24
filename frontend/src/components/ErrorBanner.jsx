export default function ErrorBanner({ message, variant = "error", onDismiss }) {
  if (!message) return null;
  return (
    <div className={`banner banner-${variant}`} role="alert">
      <span>{message}</span>
      {onDismiss ? (
        <button
          type="button"
          className="banner-dismiss"
          onClick={onDismiss}
          aria-label="Dismiss message"
        >
          ×
        </button>
      ) : null}
    </div>
  );
}
