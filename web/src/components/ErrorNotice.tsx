import type { SearchFailure } from '../lib/errors';
import './ErrorNotice.css';

export function ErrorNotice({ failure }: { failure: SearchFailure }) {
  return (
    <div className="error-notice" role="alert">
      <p className="error-notice__title">{failure.title}</p>
      <p className="error-notice__detail">{failure.detail}</p>
    </div>
  );
}
