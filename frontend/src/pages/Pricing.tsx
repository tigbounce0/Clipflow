import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import api from '../api'
import './Pricing.css'

interface Plan {
  name: string
  price_monthly_usd: number
  minutes_per_month: number
  features: string[]
  watermark: boolean
}

export default function Pricing() {
  const [plans, setPlans] = useState<Record<string, Plan>>({})
  const [loading, setLoading] = useState(true)
  const { user } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    api.get('/api/subscription/plans')
      .then(res => setPlans(res.data))
      .catch(() => {
        // Fallback demo data
        setPlans({
          free: { name: 'Free', price_monthly_usd: 0, minutes_per_month: 60, features: ['60 min/month', 'SD exports', 'Watermark on clips', 'Community support'], watermark: true },
          starter: { name: 'Starter', price_monthly_usd: 9.99, minutes_per_month: 300, features: ['300 min/month', 'HD exports', 'No watermark', 'Basic support'], watermark: false },
          pro: { name: 'Pro', price_monthly_usd: 24.99, minutes_per_month: 1500, features: ['1500 min/month', '4K exports', 'No watermark', 'Priority support'], watermark: false },
          unlimited: { name: 'Unlimited', price_monthly_usd: 49.99, minutes_per_month: 0, features: ['Unlimited minutes', '4K exports', 'No watermark', '24/7 support'], watermark: false },
        })
      })
      .finally(() => setLoading(false))
  }, [])

  const handleUpgrade = async (plan: string) => {
    if (!user) {
      navigate('/signup')
      return
    }
    if (plan === 'free') return
    try {
      const res = await api.post(`/api/subscription/create-checkout?plan=${plan}`)
      if (res.data.checkout_url) {
        window.location.href = res.data.checkout_url
      } else if (res.data.status === 'demo_upgrade') {
        navigate('/dashboard')
      }
    } catch {
      alert('Upgrade failed. Please try again.')
    }
  }

  if (loading) return <div className="container"><p>Loading plans...</p></div>

  const planKeys = Object.keys(plans)

  return (
    <div className="pricing container">
      <h2>Simple, transparent pricing</h2>
      <p className="pricing-subtitle">Start free, upgrade when you need more</p>

      <div className="pricing-grid">
        {planKeys.map((key, i) => {
          const plan = plans[key]
          const isFeatured = key === 'pro'
          return (
            <div key={key} className={`pricing-card ${isFeatured ? 'featured' : ''}`}>
              <div className="plan-name">{plan.name}</div>
              <div className="plan-price">
                ${plan.price_monthly_usd}<span>/mo</span>
              </div>
              <div className="plan-period">per month</div>
              <div className="plan-minutes">
                {plan.minutes_per_month === 0 ? 'Unlimited' : `${plan.minutes_per_month}`} minutes
              </div>
              <ul className="plan-features">
                {plan.features.map((f, fi) => (
                  <li key={fi}>{f}</li>
                ))}
              </ul>
              <button
                className={`btn ${key === 'free' ? 'btn-secondary' : 'btn-primary'} btn-pricing`}
                onClick={() => handleUpgrade(key)}
                disabled={key === 'free' && user?.subscription_tier === 'free'}
              >
                {key === 'free' ? 'Get Started' : user?.subscription_tier === key ? 'Current Plan' : 'Upgrade'}
              </button>
            </div>
          )
        })}
      </div>

      <p className="watermark-note">
        Free tier exports include a Cliplynne watermark. Upgrade to remove it.
      </p>
    </div>
  )
}