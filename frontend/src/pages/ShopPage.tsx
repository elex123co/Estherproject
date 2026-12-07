import { useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { Card } from "../components/ui";
import { SHOP_URL } from "../services/api";

export const SHOP_SCREENS = [
  {
    id: "home", title: "Home page", short: "The public front page with the product list.",
    what: "The front page every visitor lands on. It has a banner, category filters and the product list, with a search box, a cart link and a sign-in link.",
    target: "It is the busiest, most exposed page. A flood of requests aimed at it is what a denial-of-service attack looks like (DoS Hulk, DDoS in Viona). The server behind it can also be scanned for open ports (PortScan).",
  },
  {
    id: "product", title: "Product page", short: "One product with an Add to cart button.",
    what: "Shows one product with its description, a quantity picker and an Add to cart button. A product number that does not exist returns a not-found page.",
    target: "Normal shoppers open a few products and leave. Very fast, repeated requests across many product pages look like automated crawling or probing, which is unlike normal browsing.",
  },
  {
    id: "search", title: "Search results", short: "Products matching what was typed.",
    what: "A visitor types a word and sees the matching products. The text typed is escaped, so it cannot run in the page.",
    target: "Any page that takes typed input is where web attacks are attempted (the web attack classes in the dataset). Viona judges the traffic pattern of such requests, not the words typed.",
  },
  {
    id: "cart", title: "Cart", short: "Items chosen so far and the total.",
    what: "Lists the chosen items with quantities and a total, with a Checkout button.",
    target: "This is ordinary customer traffic. It is the kind of normal activity Viona must not flag. It is used to measure false alarms.",
  },
  {
    id: "login", title: "Sign in", short: "The only login on the site.",
    what: "A username and password form. The lab account is demo with password demo-pass.",
    target: "The login is what a password-guessing (brute-force) attack goes after: the same form submitted over and over with different passwords. Viona sees this as repeated, regular connections.",
  },
  {
    id: "checkout", title: "Checkout", short: "A test order. No payment is taken.",
    what: "Takes a name, a made-up address and a note, and places a test order. There are no payment fields and nothing is sold.",
    target: "Normal customer traffic again. Together with the cart it forms the benign traffic that the attacks are mixed into.",
  },
] as const;

export function ShopPage() {
  const { hash } = useLocation();
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [hash]);

  return (
    <div className="page">
      <div className="page-head">
        <h1>Kora Goods</h1>
        <p className="muted">
          The website being protected and attacked in the lab. It is a fictional shop: no real products, no payments, and it is only run inside the isolated lab network.
          <br /><a href={SHOP_URL} target="_blank" rel="noopener noreferrer">Open the live shop</a> | <Link to="/viona">Back to Viona</Link>
        </p>
      </div>
      {SHOP_SCREENS.map((p) => (
        <div key={p.id} id={p.id}>
          <Card title={p.title}>
            <div className="stack">
              <img src={`/viona/shop_${p.id}.jpg`} alt={`Kora Goods ${p.title}`} style={{ width: "100%", maxWidth: 900, borderRadius: 8, border: "1px solid #263445" }} />
              <p style={{ margin: 0 }}><strong>What it is.</strong> {p.what}</p>
              <p style={{ margin: 0 }}><strong>What an attacker would go after.</strong> {p.target}</p>
            </div>
          </Card>
        </div>
      ))}
      <p><Link to="/viona">Back to Viona to run a simulated attack</Link></p>
    </div>
  );
}
