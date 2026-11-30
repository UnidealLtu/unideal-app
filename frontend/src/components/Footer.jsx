import { Link } from 'react-router-dom';

export default function Footer() {
  return (
    <footer className="footer">
      <div className="container">
        <Link to="/privacy">Privacy</Link>
        <span>© {new Date().getFullYear()} unideal. All rights reserved.</span>
      </div>
    </footer>
  );
}
