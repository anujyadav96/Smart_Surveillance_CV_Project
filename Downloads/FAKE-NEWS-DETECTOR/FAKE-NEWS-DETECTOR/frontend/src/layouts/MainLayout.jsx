import { Outlet, useLocation } from 'react-router-dom'
import Footer from '../components/Footer'
import Navbar from '../components/Navbar'
import PageTransition from '../components/PageTransition'

export default function MainLayout() {
  const { pathname } = useLocation()
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="flex-1"><PageTransition key={pathname}><Outlet /></PageTransition></main>
      <Footer />
    </div>
  )
}
