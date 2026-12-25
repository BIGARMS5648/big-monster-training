import './ui/style.css';
import { App } from './ui/app';
const app = new App(); (window as unknown as { __app: App }).__app = app; void app.start();
