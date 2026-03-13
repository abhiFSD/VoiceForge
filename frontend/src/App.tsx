import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Navbar } from './components/Navbar'
import { Footer } from './components/Footer'
import { LandingPage } from './pages/LandingPage'
import { ConversationPage } from './pages/ConversationPage'

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen flex flex-col animated-bg noise">
        <Navbar />
        <main className="flex-1 flex flex-col">
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/conversation" element={<ConversationPage />} />
          </Routes>
        </main>
        <Routes>
          <Route path="/" element={<Footer />} />
        </Routes>
      </div>
    </BrowserRouter>
  )
}

export default App
