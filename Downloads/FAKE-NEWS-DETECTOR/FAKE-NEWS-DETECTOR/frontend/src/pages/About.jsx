import { developer } from '../config/developer'

const Section = ({ title, children }) => (
  <section className="glass-card p-6"><h2 className="text-xl font-extrabold">{title}</h2><div className="text-muted mt-3 space-y-2 text-sm leading-relaxed">{children}</div></section>
)

export default function About() {
  return (
    <div className="mx-auto max-w-4xl space-y-5 px-4 py-14 sm:px-6">
      <h1 className="text-4xl font-extrabold">About Fake News Detector</h1>
      <Section title="Project introduction">
        <p>Fake News Detector is a full-stack web application that uses a machine-learning text classifier to flag news that resembles misleading articles. It accepts text, article links and screenshots, explains its output, and keeps a private history for each user.</p>
      </Section>
      <Section title="Problem statement">
        <p>Misleading stories spread faster than they can be checked. Readers need a quick, transparent first signal that tells them when to slow down and verify, without pretending that software can decide what is true.</p>
      </Section>
      <Section title="Objectives">
        <ul className="list-disc space-y-1 pl-5"><li>Build a genuine ML pipeline with reproducible training and honest evaluation.</li><li>Explain predictions using the model's own learned weights.</li><li>Keep model classification separate from independent fact-checking.</li><li>Protect users with authentication, validation and rate limiting.</li></ul>
      </Section>
      <Section title="Machine learning methodology">
        <ol className="list-decimal space-y-1 pl-5"><li>Load the Kaggle Fake and Real News dataset (or WELFake), remove missing values and duplicates.</li><li>Clean text, removing links, HTML and publisher give-aways such as "(Reuters)", then tokenise with NLTK and drop stop-words.</li><li>Split into training and test sets with a fixed random seed and stratification.</li><li>Fit a TF-IDF vectoriser on the training data only, to avoid leakage.</li><li>Train Logistic Regression, Multinomial Naive Bayes and Passive Aggressive classifiers.</li><li>Select the best model by macro F1-score on the held-out test set and report accuracy, precision, recall and the confusion matrix.</li></ol>
        <p>Word-level explanations are the TF-IDF value multiplied by the model's learned weight for that word.</p>
      </Section>
      <Section title="Technologies used">
        <p>React, Vite, Tailwind CSS, React Router, Axios, Recharts, Framer Motion; Python, FastAPI, Pydantic; scikit-learn, NLTK, pandas, NumPy; MongoDB Atlas; Tesseract OCR; JWT authentication; ReportLab for PDF reports.</p>
      </Section>
      <Section title="Limitations">
        <p>The model learns style patterns from a specific dataset and can fail on other topics, years or publishers. It cannot check facts. Treat the output as a prompt to verify, never as a verdict.</p>
      </Section>
      <Section title="Future scope">
        <ul className="list-disc space-y-1 pl-5"><li>Transformer models such as DistilBERT with SHAP explanations.</li><li>Multilingual support, including Hindi.</li><li>Email delivery for password resets.</li><li>Publisher credibility data and browser extension.</li></ul>
      </Section>
      <Section title="Developer information">
        <p><strong className="text-[var(--text)]">{developer.name}</strong><br />{developer.program}<br />Project guide: {developer.guide}</p>
        {developer.github && <a className="text-accent underline" href={developer.github} target="_blank" rel="noreferrer noopener">GitHub repository</a>}
      </Section>
    </div>
  )
}
