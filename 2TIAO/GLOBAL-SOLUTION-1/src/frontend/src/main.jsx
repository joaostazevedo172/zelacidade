import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
// fontes self-hosted (funcionam offline e sem depender do Google Fonts)
import '@fontsource/instrument-serif/400.css'
import '@fontsource/instrument-serif/400-italic.css'
import '@fontsource/manrope/400.css'
import '@fontsource/manrope/500.css'
import '@fontsource/manrope/600.css'
import '@fontsource/manrope/700.css'
import './styles.css'

createRoot(document.getElementById('root')).render(<React.StrictMode><App /></React.StrictMode>)
