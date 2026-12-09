import { REPO_URL } from '../config';
import { PRESENTATION_PATH, USE_PATH, route } from '../router';
import { LogoMark } from './icons';
import './Header.css';

interface HeaderProps {
  spotify: { enabled: boolean; signedIn: boolean; onConnect: () => void };
}

const HOME = import.meta.env.BASE_URL;

export function Header({ spotify }: HeaderProps) {
  return (
    <header className="header">
      <a className="header__brand" href={HOME}>
        <LogoMark width={22} height={22} />
        Beat Recommender
      </a>
      <nav className="header__nav" aria-label="Site">
        {spotify.enabled && spotify.signedIn ? (
          <span className="badge badge--green">Spotify connected</span>
        ) : null}
        {spotify.enabled && !spotify.signedIn ? (
          <button type="button" className="btn btn--ghost" onClick={spotify.onConnect}>
            Connect Spotify
          </button>
        ) : null}
        <a className="header__link" href={PRESENTATION_PATH} onClick={route}>
          Presentation
        </a>
        <a className="header__link" href={USE_PATH} onClick={route}>
          Use of this project
        </a>
        <a className="header__link" href={REPO_URL} target="_blank" rel="noreferrer">
          GitHub
        </a>
      </nav>
    </header>
  );
}
