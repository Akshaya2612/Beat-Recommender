import '@fontsource-variable/inter';
import { LazyMotion, MotionConfig, domAnimation } from 'motion/react';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { Root } from './Root';
import './styles/tokens.css';
import './styles/global.css';

const root = document.getElementById('root');
if (!root) throw new Error('Missing #root element');

createRoot(root).render(
  <StrictMode>
    {/* "user" makes motion drop transform animations when the OS asks for reduced motion. */}
    <MotionConfig reducedMotion="user">
      <LazyMotion features={domAnimation} strict>
        <Root />
      </LazyMotion>
    </MotionConfig>
  </StrictMode>,
);
