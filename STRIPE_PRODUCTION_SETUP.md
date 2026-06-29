# Stripe Production Setup Guide

Before deploying ArborAI to production, you must transition Stripe from test mode to live mode. The application code no longer contains hardcoded test keys and expects valid environment variables.

## 1. Get Live API Keys
1. Log into your [Stripe Dashboard](https://dashboard.stripe.com/).
2. Toggle the **"Test mode"** switch off in the top right corner.
3. Go to **Developers > API keys**.
4. Copy your `Publishable key` (for Next.js frontend) and `Secret key` (for FastAPI backend).
5. Add the Secret key to your production environment variables:
   ```env
   STRIPE_API_KEY=sk_live_...
   ```

## 2. Set Up Webhooks
1. Go to **Developers > Webhooks**.
2. Click **Add endpoint**.
3. Set the Endpoint URL to your production domain: `https://api.arborai.com/api/v1/billing/webhook`.
4. Select the following events to listen to:
   - `checkout.session.completed`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.payment_succeeded`
   - `invoice.payment_failed`
5. Click **Add endpoint**.
6. Reveal the **Signing secret** and add it to your production environment variables:
   ```env
   STRIPE_WEBHOOK_SECRET=whsec_...
   ```

## 3. Create Products and Prices
1. Go to **Products > Add product**.
2. Create the following three subscription tiers. For each, create a recurring monthly price.
   - **Starter Plan**: e.g., $49/mo
   - **Growth Plan**: e.g., $149/mo
   - **Scale Plan**: e.g., $299/mo
3. Copy the **Price ID** (`price_...`) for each tier.
4. Add them to your production environment variables:
   ```env
   STRIPE_PRICE_STARTER=price_...
   STRIPE_PRICE_GROWTH=price_...
   STRIPE_PRICE_SCALE=price_...
   ```

## 4. Final Validation
Once deployed, perform a live test using a real credit card (you can immediately refund it from the Stripe Dashboard):
1. Sign up for a new tenant.
2. Navigate to the Billing dashboard and click "Subscribe to Starter".
3. Complete the Stripe Checkout session.
4. Verify the webhook successfully upgrades the tenant's plan.
5. Test an upgrade to Growth plan via the Customer Portal.
6. Test a cancellation via the Customer Portal.
