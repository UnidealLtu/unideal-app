export default function Privacy() {
  return (
    <main className="privacy-policy">
      <h1>Privacy Policy</h1>
      <p><strong>Last updated: December 2, 2026</strong></p>

      <section>
        <h2>1. Introduction</h2>
        <p>
          Unideal is a marketplace where users can browse, create and
          manage listings for buying and selling items.
        </p>
        <p>
          We respect your privacy and aim to handle personal information
          responsibly and in accordance with the General Data Protection
          Regulation (GDPR).
        </p>
      </section>

      <section>
        <h2>2. Information We Collect</h2>
        <p>
          When using unideal, the following personal information
          may be collected:
        </p>
        <ul>
          <li>
            <strong>Account information:</strong> Username, name,
            email address and a unique user ID.
          </li>
          <li>
            <strong>Listing information:</strong> Titles, descriptions,
            prices, locations and uploaded images.
          </li>
          <li>
            <strong>Account activity:</strong> Listings created by a user
            and, where supported, saved favorites.
          </li>
          <li>
            <strong>Authentication information:</strong> Information
            needed to manage login sessions through Keycloak.
          </li>
        </ul>
      </section>

      <section>
        <h2>3. How We Use Your Information</h2>
        <p>We process personal information to:</p>
        <ol>
          <li>Create and manage user accounts.</li>
          <li>Authenticate users securely.</li>
          <li>Allow users to create, edit and delete listings.</li>
          <li>Display listings to other users.</li>
          <li>Maintain and protect the application.</li>
        </ol>
        <p>
          The applicable legal basis under GDPR must be established
          and documented for each processing purpose before the
          service is publicly launched.
        </p>
      </section>

      <section>
        <h2>4. Data Storage and Security</h2>
        <p>
          Unideal uses Keycloak for authentication and PostgreSQL
          for application data. Uploaded listing images are stored
          separately.
        </p>
        <p>
          Access to certain application functions is restricted
          through authentication and authorization.
        </p>
        <p>
          Listing information, including images and seller names,
          may be visible to other users.
        </p>
      </section>

      <section>
        <h2>5. Data Retention</h2>
        <p>
          Personal information is retained only for as long as
          necessary for its intended purpose.
        </p>
        <p>
          <strong>Retention periods:</strong> 
          Unideal is currently a development and testing project. 
          Personal information, including account details, 
          listings and uploaded images, is stored for development and testing purposes.
        </p>
      </section>

      <section>
        <h2>6. Your Rights</h2>
        <p>Under GDPR, you may have the right to:</p>
        <ul>
          <li>Access your personal information.</li>
          <li>Request correction of inaccurate information.</li>
          <li>Request deletion of your personal information.</li>
          <li>Restrict or object to certain processing.</li>
          <li>Request data portability, where applicable.</li>
        </ul>
        <p>
          You may also submit a complaint to the Swedish Authority
          for Privacy Protection (IMY).
        </p>
      </section>

      <section>
        <h2>7. Cookies and Local Storage</h2>
        <p>
          Unideal may use browser storage or cookies to support
          authentication and application functionality.
        </p>
        <p>
          Authentication sessions are managed through Keycloak.
          Some information may remain in the browser until
          the session ends or the stored data is cleared.
        </p>
      </section>
    </main>
  );
}
