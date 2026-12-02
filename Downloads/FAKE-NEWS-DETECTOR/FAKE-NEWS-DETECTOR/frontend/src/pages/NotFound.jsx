import { Link } from 'react-router-dom'
import { EmptyState } from '../components/ui'

export default function NotFound() {
  return (
    <section className="mx-auto max-w-2xl px-4 py-24">
      <EmptyState title="Page not found" text="The page you are looking for does not exist or was moved." action={<Link to="/" className="btn-primary">Back to Home</Link>} />
    </section>
  )
}
