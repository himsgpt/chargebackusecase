# Cost Analysis & Financial Projections

## Cost Philosophy

**Principle**: Minimize costs until revenue justifies investment. Bootstrap to profitability.

**Target**: <$50/month until first paying customer, <$200/month until $1k MRR

---

## Startup Costs (One-Time)

| Item | Cost | Required? | Notes |
|------|------|-----------|-------|
| Domain name | $12 | ✅ Yes | .com domain for 1 year |
| Logo/branding | $0 | ❌ No | Use Canva free tier |
| Legal (Terms/Privacy) | $0-500 | ⚠️ Maybe | Use templates first, lawyer if needed |
| SSL certificate | $0 | ✅ Yes | Free (Let's Encrypt via Railway/Vercel) |
| Development tools | $0 | ✅ Yes | All free (VS Code, Docker, Git) |
| **Total** | **$12-512** | | **Start with $12** |

**Decision**: Start with $12 (domain only), add legal docs if needed after first revenue.

---

## Monthly Operating Costs

### Phase 1: Development (Weeks 1-5)

| Category | Item | Cost | Notes |
|----------|------|------|-------|
| **Infrastructure** | Local development | $0 | Your machine |
| | Docker Desktop | $0 | Free |
| | ngrok (webhook testing) | $0 | Free tier |
| **AI/LLM** | OpenAI (testing) | $5-10 | ~5,000 test calls |
| | OR Ollama (local) | $0 | Free, uses your compute |
| **Services** | Stripe (test mode) | $0 | Free |
| | GitHub | $0 | Free public repos |
| **Tools** | VS Code | $0 | Free |
| | Postman | $0 | Free tier |
| **Total** | | **$5-10** | **Or $0 with Ollama** |

---

### Phase 2: Beta/Launch (Weeks 6-12)

| Category | Item | Cost | Notes |
|----------|------|------|-------|
| **Hosting** | Railway (backend + DB + Redis) | $0-15 | $5 credit, then ~$10-15 |
| | Vercel (frontend) | $0 | Free tier (100GB bandwidth) |
| **Database** | PostgreSQL (Railway) | Included | In Railway cost |
| | Redis (Railway) | Included | In Railway cost |
| **AI/LLM** | OpenAI GPT-4o-mini | $10-50 | $0.001 per dispute × 10-50K disputes |
| | OR Ollama (local/VPS) | $0-5 | Free local, or $5 VPS |
| **Observability** | LangSmith | $0 | Free tier (5K traces/month) |
| | Sentry | $0 | Free tier (5K errors/month) |
| | UptimeRobot | $0 | Free tier (50 monitors) |
| **Email** | Mailchimp | $0 | Free tier (500 contacts) |
| | Transactional (Resend) | $0 | Free tier (100 emails/day) |
| **Domain** | Domain renewal | $1 | Amortized ($12/year) |
| **Total** | | **$11-66** | **Target: <$50** |

**Optimization**: Use Ollama locally to reduce LLM costs to $0-5.

---

### Phase 3: Growth (Months 4-6)

| Category | Item | Cost | Notes |
|----------|------|------|-------|
| **Hosting** | Railway Pro | $20-50 | Scaled resources |
| | Vercel | $0-20 | Free or Pro if needed |
| **Database** | PostgreSQL (Railway) | Included | Or dedicated: $25 |
| | Redis | Included | |
| **AI/LLM** | OpenAI | $100-500 | Higher volume (100K+ disputes) |
| **Observability** | LangSmith | $0-39 | May need paid tier |
| | Sentry | $0-26 | May need paid tier |
| | Monitoring | $10 | Better Stack or similar |
| **Email** | Mailchimp | $0-20 | May exceed free tier |
| **Tools** | Misc SaaS | $20 | Analytics, etc. |
| **Total** | | **$150-665** | **Avg: ~$400** |

---

### Phase 4: Scale (Months 7-12)

| Category | Item | Cost | Notes |
|----------|------|------|-------|
| **Hosting** | Railway/AWS | $100-500 | Scaled infrastructure |
| **Database** | Managed Postgres | $50-200 | Dedicated, optimized |
| **AI/LLM** | OpenAI | $500-2,000 | High volume (500K+ disputes) |
| **Observability** | Full stack | $100-300 | Paid tiers for all tools |
| **Email** | SendGrid/Mailchimp | $50-100 | Higher volume |
| **Team** | Customer Success | $2,500 | Part-time hire |
| **Tools** | SaaS subscriptions | $100 | Various tools |
| **Total** | | **$3,400-5,600** | **Avg: ~$4,500** |

---

## Cost Per Dispute Analysis

### LLM Costs (Detailed)

**Assumptions**:
- Classification: 500 input tokens, 100 output tokens
- Decision: 1,000 input tokens, 200 output tokens
- Evidence Building: 500 input tokens, 700 output tokens
- **Total per dispute**: 2,000 input tokens, 1,000 output tokens

#### Option 1: OpenAI GPT-4o-mini (RECOMMENDED)
**Pricing**: $0.150/1M input, $0.600/1M output

**Cost per dispute**:
- Input: 2,000 × $0.150/1M = $0.0003
- Output: 1,000 × $0.600/1M = $0.0006
- **Total: $0.0009 (~$0.001)**

**Monthly cost by volume**:
- 100 disputes: $0.10
- 1,000 disputes: $1.00
- 10,000 disputes: $10.00
- 100,000 disputes: $100.00

---

#### Option 2: OpenAI GPT-4o
**Pricing**: $2.50/1M input, $10.00/1M output

**Cost per dispute**: ~$0.015 (15x more expensive)

**Verdict**: ❌ Too expensive for MVP

---

#### Option 3: Anthropic Claude 3.5 Haiku
**Pricing**: $0.80/1M input, $4.00/1M output

**Cost per dispute**: ~$0.006 (6x more expensive than GPT-4o-mini)

**Verdict**: ⚠️ Good quality, but pricier

---

#### Option 4: Ollama (Llama 3.1 8B) - Local
**Pricing**: $0 (your compute)

**Requirements**:
- 8GB RAM minimum
- CPU: Modern multi-core (or GPU for faster inference)
- Storage: 5GB for model

**Cost per dispute**: $0 (electricity negligible)

**Monthly cost**: $0

**Verdict**: ✅ Best for zero-cost MVP

---

#### Option 5: Ollama on VPS (Hetzner CAX11)
**VPS Cost**: €4.51/month (~$5)
**Specs**: 2 vCPU, 4GB RAM, 40GB SSD

**Cost per dispute**: $5 / 1,000 disputes = $0.005

**Verdict**: ✅ Good for production if you want local control

---

#### Option 6: Groq (Fast Inference)
**Pricing**: FREE tier (limited requests), then pay-as-you-go

**Speed**: 10x faster than OpenAI
**Models**: Llama 3.1, Mixtral

**Cost per dispute**: $0 (free tier) or ~$0.001 (paid)

**Verdict**: ✅ Excellent for MVP - fast and free

---

### Infrastructure Costs (Detailed)

#### Railway Cost Breakdown

**Free Tier**:
- $5 credit/month
- Covers ~500MB RAM, 1GB storage, 100GB bandwidth

**Typical MVP Usage**:
- Backend API: 256MB RAM, 1GB storage
- Worker: 256MB RAM
- Postgres: 256MB RAM, 1GB storage
- Redis: 128MB RAM

**Estimated Cost**: $10-15/month (after free credit)

**At Scale** (100 users, 10K disputes/month):
- Backend: 512MB RAM → $5
- Worker: 512MB RAM → $5
- Postgres: 1GB RAM, 5GB storage → $10
- Redis: 256MB RAM → $3
- **Total: ~$23/month**

---

#### Vercel Cost Breakdown

**Free Tier**:
- 100GB bandwidth/month
- Unlimited deployments
- Serverless functions (100GB-hours)

**Typical MVP Usage**:
- Static site: ~1GB/month
- API calls: Minimal (backend on Railway)

**Estimated Cost**: $0/month (well within free tier)

**At Scale** (10K visitors/month):
- Bandwidth: ~10GB
- Still free tier

**Verdict**: Free for foreseeable future

---

## Revenue vs. Cost Analysis

### Scenario 1: Conservative (10 customers by Month 3)

**Revenue**:
- Base fees: 10 × $49 = $490/month
- Success fees: 10 × $300 recovered × 15% = $450/month
- **Total MRR: $940**

**Costs**:
- Infrastructure: $50
- LLM: $20 (2,000 disputes/month)
- Tools: $10
- **Total: $80/month**

**Profit**: $940 - $80 = **$860/month** (91% margin)

**Break-even**: 2 customers

---

### Scenario 2: Optimistic (30 customers by Month 6)

**Revenue**:
- Base fees: 30 × $49 = $1,470/month
- Success fees: 30 × $400 recovered × 15% = $1,800/month
- **Total MRR: $3,270**

**Costs**:
- Infrastructure: $100
- LLM: $60 (6,000 disputes/month)
- Tools: $50
- Customer Success: $2,500 (hired at this point)
- **Total: $2,710/month**

**Profit**: $3,270 - $2,710 = **$560/month** (17% margin)

**Note**: Margin drops due to hiring, but still profitable

---

### Scenario 3: Scale (100 customers by Month 12)

**Revenue**:
- Base fees: 100 × $49 = $4,900/month
- Success fees: 100 × $500 recovered × 15% = $7,500/month
- **Total MRR: $12,400**

**Costs**:
- Infrastructure: $500
- LLM: $200 (20,000 disputes/month)
- Tools: $200
- Customer Success: $3,000
- Developer: $6,000 (hired at this point)
- **Total: $9,900/month**

**Profit**: $12,400 - $9,900 = **$2,500/month** (20% margin)

**Annual Profit**: ~$30,000 (after paying yourself $72k salary)

---

## Cost Optimization Strategies

### Strategy 1: Use Ollama Locally (MVP Phase)
**Savings**: $50-100/month
**Trade-off**: Slightly lower quality, need to run locally
**Verdict**: ✅ Do this for first 3 months

### Strategy 2: Delay Hiring
**Savings**: $2,500-6,000/month
**Trade-off**: More work for you
**Verdict**: ✅ Don't hire until $5k MRR

### Strategy 3: Use Free Tiers Aggressively
**Savings**: $50-100/month
**Examples**: Vercel, LangSmith, Sentry, UptimeRobot
**Verdict**: ✅ Maximize free tiers

### Strategy 4: Batch LLM Calls
**Savings**: 10-20% on LLM costs
**How**: Process multiple disputes in single call
**Verdict**: ⚠️ Optimize later, not MVP

### Strategy 5: Cache Common Responses
**Savings**: 20-30% on LLM costs
**How**: Cache evidence templates by dispute type
**Verdict**: ⚠️ Add in Month 3-4

---

## Financial Projections (12 Months)

| Month | Customers | MRR | Costs | Profit | Cumulative |
|-------|-----------|-----|-------|--------|------------|
| 1 | 0 | $0 | $10 | -$10 | -$10 |
| 2 | 1 | $100 | $20 | $80 | $70 |
| 3 | 3 | $300 | $30 | $270 | $340 |
| 4 | 5 | $500 | $50 | $450 | $790 |
| 5 | 8 | $800 | $80 | $720 | $1,510 |
| 6 | 12 | $1,200 | $100 | $1,100 | $2,610 |
| 7 | 18 | $1,800 | $150 | $1,650 | $4,260 |
| 8 | 25 | $2,500 | $200 | $2,300 | $6,560 |
| 9 | 35 | $3,500 | $2,800* | $700 | $7,260 |
| 10 | 50 | $5,000 | $3,000 | $2,000 | $9,260 |
| 11 | 70 | $7,000 | $3,500 | $3,500 | $12,760 |
| 12 | 100 | $10,000 | $4,000 | $6,000 | $18,760 |

*Month 9: Hire customer success ($2,500)

**Key Insights**:
- Break-even: Month 2
- Profitable from Month 2 onwards
- $18,760 profit in first year (after costs, before salary)
- Can pay yourself $50k salary and still be profitable by Month 12

---

## Unit Economics

### Customer Acquisition Cost (CAC)

**Phase 1 (Months 1-3)**: $0
- Organic channels only (IH, Reddit, Twitter)
- Your time is free (sweat equity)

**Phase 2 (Months 4-6)**: $0-50 per customer
- Still mostly organic
- Some paid experiments (Google Ads, Twitter Ads)

**Phase 3 (Months 7-12)**: $50-100 per customer
- Paid ads at scale
- Content marketing (paid writers)

---

### Lifetime Value (LTV)

**Assumptions**:
- Average customer lifetime: 12 months (conservative)
- Monthly churn: 8%
- Average revenue per customer: $100/month (base + success fees)

**LTV Calculation**:
- LTV = $100 × (1 / 0.08) = $1,250

**LTV:CAC Ratio**:
- Phase 1: Infinite (CAC = $0)
- Phase 2: 25:1 ($1,250 / $50)
- Phase 3: 12.5:1 ($1,250 / $100)

**Verdict**: ✅ Excellent unit economics (target is 3:1)

---

### Payback Period

**Calculation**: CAC / Monthly Revenue

**Phase 1**: 0 months (CAC = $0)
**Phase 2**: 0.5 months ($50 / $100)
**Phase 3**: 1 month ($100 / $100)

**Verdict**: ✅ Very fast payback (target is <12 months)

---

## Cost Reduction Roadmap

### Immediate (Months 1-3)
- [ ] Use Ollama locally (save $50/month)
- [ ] Use free tiers for all tools (save $50/month)
- [ ] Run on local machine (save $15/month)
- [ ] Manual billing (save $20/month Stripe Billing)
- **Total Savings: $135/month**

### Short-term (Months 4-6)
- [ ] Optimize LLM prompts (reduce tokens by 20%)
- [ ] Cache common responses (reduce LLM calls by 20%)
- [ ] Batch processing (reduce API calls)
- **Total Savings: $20-50/month**

### Long-term (Months 7-12)
- [ ] Fine-tune smaller model (reduce LLM costs by 50%)
- [ ] Negotiate Railway discount (10-20% off)
- [ ] Move to AWS if cheaper at scale
- **Total Savings: $100-500/month**

---

## Investment Requirements

### Bootstrap Path (RECOMMENDED)
**Initial Investment**: $12 (domain)
**Monthly Investment**: $0-50 (covered by early revenue)
**Time to Profitability**: Month 2
**Total Capital Required**: <$200

**Pros**:
- No dilution
- Full control
- Sustainable from day 1
- Proves business model

**Cons**:
- Slower growth
- More work for founder
- Limited marketing budget

---

### Funded Path (Alternative)
**Seed Round**: $100k-500k
**Use of Funds**:
- Founder salary: $50k/year
- Developer: $80k/year
- Marketing: $50k/year
- Infrastructure: $20k/year

**Pros**:
- Faster growth
- Can hire team
- More marketing

**Cons**:
- Dilution (10-20%)
- Pressure to scale fast
- May not be necessary

**Decision**: Bootstrap first, raise only if needed for scale

---

## Key Financial Decisions

1. ✅ **Bootstrap** (don't raise money initially)
2. ✅ **Minimize costs** (<$50/month until revenue)
3. ✅ **Use free tiers** aggressively
4. ✅ **Ollama for MVP** (switch to OpenAI if needed)
5. ✅ **No hiring** until $5k MRR
6. ✅ **Reinvest profits** (not dividends)
7. ✅ **Track unit economics** from day 1
8. ✅ **Optimize for profit** (not growth at all costs)
9. ✅ **Pay yourself** only after profitable
10. ✅ **Raise money** only if needed for scale

---

## Financial Metrics Dashboard

### Track These Weekly
- MRR (Monthly Recurring Revenue)
- Customer count
- Churn rate
- CAC (Customer Acquisition Cost)
- LTV (Lifetime Value)
- Gross margin
- Burn rate (if not profitable)

### Track These Monthly
- LTV:CAC ratio
- Payback period
- Revenue per customer
- Cost per dispute
- Infrastructure costs
- LLM costs

---

**CFO Approval**: ✅ Financial plan locked, ready to execute

**Bottom Line**: Start with $12, reach profitability by Month 2, $10k MRR by Month 12, all while staying lean and profitable. 💰
