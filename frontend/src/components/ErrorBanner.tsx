interface Props {
  message: string;
}
export default function ErrorBanner({ message }: Props) {
  return (
    <div role="alert" aria-live="assertive" aria-atomic="true" className="error-banner">
      <span className="error-banner__icon" aria-hidden="true">⚠</span>
      <div>
        <strong>Error: </strong>{message}
      </div>
    </div>
  );
}
