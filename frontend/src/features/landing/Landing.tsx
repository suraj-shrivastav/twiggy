import { ThemeToggle } from "@/components/ThemeToggle";
import Image from "next/image";
import { MisoPortrait } from "@/features/mascot";
import { cravings, clients, REPO_URL } from "./content";
import { AuthorLinks } from "./AuthorLinks";
import { Corners, Mark, Snippets, Spark } from "./parts";
import "./landing.css";

const links = [
  ["#how", "How it works"],
  ["#mcp", "MCP"],
  ["#features", "Features"],
  ["/docs", "Docs"],
  ["#faq", "FAQ"],
];

function Nav() {
  return (
    <nav className="bar" aria-label="Main">
      <Mark />
      <ul className="bar-links">
        {links.map(([href, label]) => (
          <li key={href}>
            <a href={href}>{label}</a>
          </li>
        ))}
      </ul>
      <ThemeToggle />
      <a className="quiet signin" href="#signin">
        Sign in
      </a>
      <a className="act" href="#signup">
        <span>
          Start<span className="more"> ordering</span>
        </span>
      </a>
      <details className="menu">
        <summary>Menu</summary>
        <ul>
          {[...links, ["#signin", "Sign in"]].map(([href, label]) => (
            <li key={href}>
              <a href={href}>{label}</a>
            </li>
          ))}
        </ul>
      </details>
    </nav>
  );
}

function Hero() {
  return (
    <div className="band ink grid lp-hero">
      <Corners />
      <Spark className="s1" />
      <Spark className="s2" />
      <p className="badge">
        <b aria-hidden="true" />
        Order by chat or from your own AI
      </p>
      <h1>
        Say what you crave. <em>Genie builds the cart.</em>
      </h1>
      <p className="lede">
        Tell Genie your mood, budget and diet. Check the total. Nothing is
        ordered until you approve.
      </p>
      <div className="actions">
        <a className="act big" href="#signup">
          Start ordering →
        </a>
        <a className="ghost big" href="#mcp">
          Connect your AI
        </a>
      </div>
      <small>Simulated delivery · No payment needed</small>
      <Demo />
    </div>
  );
}

function Demo() {
  return (
    <div className="stage">
      <div className="peek">
        <MisoPortrait mood="idle" />
      </div>
      <span className="tag t1">#Veg</span>
      <span className="tag t2">#NoPeanuts</span>
      <span className="tag t3">Under ₹300</span>
      <span className="tag t4">30 min</span>
      <figure
        className="demo"
        aria-label="Example: asking for something sweet under ₹300 gives a ₹200 cart of two desserts"
      >
        <div className="talk" aria-hidden="true">
          <p className="said step1">something sweet under ₹300</p>
          <p className="answer step2">
            Two favourites from Coastal Point 47, well under your budget.
          </p>
          <p className="chip step3">✓ Searched Pune · added 2 dishes</p>
        </div>
        <div className="basket" aria-hidden="true">
          <h2>Your cart</h2>
          <p className="item step3">
            <span>Gulab Jamun</span>
            <b>₹100</b>
          </p>
          <p className="item step4">
            <span>Chocolate Brownie</span>
            <b>₹100</b>
          </p>
          <p className="item sum step4">
            <span>Total · about 51 min</span>
            <b>₹200</b>
          </p>
          <p className="review step5">Review order →</p>
        </div>
        <figcaption>Example</figcaption>
      </figure>
    </div>
  );
}

function Ribbon() {
  const row = (copy: boolean) => (
    <ul aria-hidden={copy || undefined}>
      {cravings.map((c) => (
        <li key={c}>
          <a
            href="#signup"
            tabIndex={copy ? -1 : undefined}
            onClick={() =>
              globalThis.sessionStorage?.setItem("twiggy-draft", c)
            }
          >
            {c}
          </a>
          <Spark />
        </li>
      ))}
    </ul>
  );
  return (
    <div className="band chilli ribbon">
      <div className="track">
        {row(false)}
        {row(true)}
      </div>
    </div>
  );
}

const steps = [
  ["Say it", "Type what you want in plain words.", "“teekha paneer”"],
  ["Pick it", "Compare a short list that fits your limits.", "★ 4.8 · ₹100"],
  ["Check it", "See items, total, address and time.", "Total ₹200"],
  ["Approve it", "Confirm, then follow the simulated delivery.", "Placed ✓"],
];

function How() {
  return (
    <section className="band bone" id="how">
      <p className="kicker">How it works</p>
      <h2>Craving to order in four steps.</h2>
      <ol className="cards four">
        {steps.map(([title, text, sample], i) => (
          <li className="card rise" key={title}>
            <span className="number">{i + 1}</span>
            <h3>{title}</h3>
            <p>{text}</p>
            <span className="sample">{sample}</span>
          </li>
        ))}
      </ol>
      <dl className="stats">
        {[
          ["6", "cities"],
          ["120", "restaurants"],
          ["3,000", "dishes"],
        ].map(([n, what]) => (
          <div key={what}>
            <dt>{what} in our demo catalogue</dt>
            <dd>{n}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function Doors() {
  return (
    <section className="band bone tight">
      <h2>One cart. Two doors.</h2>
      <p className="lede">Same account. Same cart. Same rules.</p>
      <div className="cards two">
        <article className="card door rise">
          <h3>Chat on the web</h3>
          <p>Ask Genie, edit the live cart and approve with one tap.</p>
          <a className="act" href="#signup">
            Start ordering
          </a>
        </article>
        <article className="card door dark rise">
          <h3>From your AI assistant</h3>
          <p>Connect over MCP and order from the tool you already use.</p>
          <a className="act" href="#connect">
            See setup
          </a>
        </article>
      </div>
    </section>
  );
}

function Connectors() {
  return (
    <section className="band ink grid connectors" id="mcp">
      <Corners />
      <p className="kicker">MCP connectors</p>
      <h2 className="shout">
        Bring your own <em>AI assistant</em>
      </h2>
      <div className="orbit">
        <div className="holder">
          <MisoPortrait mood="proudChef" />
          <span className="held" aria-hidden="true">
            <Mark />
          </span>
        </div>
        <ul>
          {clients.map((c) => (
            <li key={c.name}>
              <a href="/docs#connect">
                <b>
                  <Image
                    src={c.logo}
                    alt=""
                    width={24}
                    height={24}
                    unoptimized
                  />
                </b>
                {c.name}
              </a>
            </li>
          ))}
        </ul>
      </div>
      <p className="badge">
        <b aria-hidden="true" />
        One URL · One token · 11 tools
      </p>
      <ul className="chips" aria-label="What your assistant can do">
        {["search", "menu", "cart", "preview", "order", "track", "cancel"].map(
          (t) => (
            <li key={t}>{t}</li>
          ),
        )}
      </ul>
      <a className="act big" href="#connect">
        Connect in 3 steps →
      </a>
      <small>
        Names and logos belong to their owners. No endorsement implied.
      </small>
    </section>
  );
}

const trust = [
  [
    "Your diet and allergies hold",
    "Dishes that break your limits cannot be added.",
    "Blocked: peanut",
  ],
  [
    "Your budget holds",
    "The cap applies to the whole order, not each dish.",
    "₹200 of ₹300",
  ],
  [
    "Nothing without your yes",
    "You see the preview first. Above ₹2,000 you approve twice.",
    "Approve · Decline",
  ],
];

function Trust() {
  return (
    <section className="band bone">
      <p className="kicker">Trust and control</p>
      <h2>Genie suggests. You decide.</h2>
      <ul className="cards three">
        {trust.map(([title, text, sample]) => (
          <li className="card dark rise" key={title}>
            <span className="sample">{sample}</span>
            <h3>{title}</h3>
            <p>{text}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

const features = [
  [
    "Chat ordering, live cart",
    "Ask, swap and change quantities. The cart updates as you talk.",
    "wide",
  ],
  [
    "Track and cancel",
    "Follow every simulated step, and cancel while the kitchen still allows it.",
    "wide",
  ],
  ["Your usual", "Reorder from your history in one line.", ""],
  ["Hinglish", "“Do samosa, no peanut” works.", ""],
  ["Schedule a meal", "Pick the time. Genie places it then.", ""],
  ["Weather picks", "Ideas that suit the meal time and sky.", ""],
  ["Taste memory", "Suggestions that learn what you like.", ""],
];

function Features() {
  return (
    <section className="band ink" id="features">
      <p className="kicker">Features</p>
      <h2>More than a menu.</h2>
      <ul className="cards bento">
        {features.map(([title, text, size]) => (
          <li className={"card rise " + size} key={title}>
            <Spark />
            <h3>{title}</h3>
            <p>{text}</p>
          </li>
        ))}
      </ul>
      <small>
        Weather data by <a href="https://open-meteo.com/">Open-Meteo.com</a> and{" "}
        <a href="https://openweathermap.org/">OpenWeather</a>
      </small>
    </section>
  );
}

function QuickConnect() {
  return (
    <section className="band bone split" id="connect">
      <div>
        <p className="kicker">Quick connect</p>
        <h2>Connect in three steps.</h2>
        <ol className="list">
          <li>
            Sign in, open <b>Profile</b>, then <b>MCP access</b>, and issue a
            token.
          </li>
          <li>Add Twiggy to your client.</li>
          <li>Ask: “Find me something sweet under ₹300.”</li>
        </ol>
        <p>Tokens last 30 days. You can revoke one at any time.</p>
        <a className="ghost" href="/docs">
          Read the MCP docs
        </a>
      </div>
      <Snippets />
    </section>
  );
}

const questions = [
  [
    "Is the food delivered?",
    "No. Ordering and delivery are simulated, and no payment is taken.",
  ],
  ["Which cities?", "Pune, Mumbai, Delhi, Bengaluru, Hyderabad and Chennai."],
  [
    "Can my AI order without asking me?",
    "Twiggy requires a preview before an order is placed. Your client is responsible for showing it and asking you.",
  ],
  [
    "Can my AI replace my cart?",
    "It is told to ask first. A client with your token can do it, so connect only clients you trust.",
  ],
  [
    "Is my token safe?",
    "It is shown once, lasts 30 days and can be revoked at any time.",
  ],
  [
    "How are allergies handled?",
    "Dishes are filtered on the allergens listed in the catalogue. This is a demo, so do not rely on it for a real allergy.",
  ],
];

function Faq() {
  return (
    <section className="band bone tight" id="faq">
      <h2>Questions, answered.</h2>
      <div className="faq">
        {questions.map(([q, a]) => (
          <details key={q}>
            <summary>{q}</summary>
            <p>{a}</p>
          </details>
        ))}
      </div>
    </section>
  );
}

export function Landing() {
  return (
    <div className="landing">
      <a className="skip" href="#how">
        Skip to content
      </a>
      <Nav />
      <Hero />
      <main>
        <Ribbon />
        <How />
        <Doors />
        <Connectors />
        <Trust />
        <Features />
        <QuickConnect />
        <Faq />
        <section className="band chilli final">
          <Corners />
          <MisoPortrait mood="hungry" />
          <h2 className="shout">Hungry yet?</h2>
          <div className="actions">
            <a className="act big" href="#signup">
              Start ordering →
            </a>
            <a className="ghost big" href="#connect">
              Connect your AI
            </a>
          </div>
        </section>
      </main>
      <footer className="band ink foot">
        <Mark />
        <p>Food ordering in your own words, with simulated delivery.</p>
        <ul>
          <li>
            <a href="/docs">MCP docs</a>
          </li>
          <li>
            <a href="/api/docs">API docs</a>
          </li>
          <li>
            <a href={REPO_URL}>Project on GitHub</a>
          </li>
        </ul>
        <small>Simulated orders. No payment required.</small>
        <AuthorLinks />
        <small>Built by Suraj</small>
      </footer>
    </div>
  );
}
