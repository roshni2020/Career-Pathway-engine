import { fireEvent, render, screen } from '@testing-library/react';
import App from './App';

test('renders the EvidPath landing page', () => {
  render(<App />);
  expect(screen.getByText('EvidPath')).toBeInTheDocument();
  expect(screen.getByRole('heading', { name: /turn your experience into a clear learning plan/i })).toBeInTheDocument();
});

test('switches between login and account creation', () => {
  render(<App />);
  expect(screen.getByRole('button', { name: 'Log In' })).toBeInTheDocument();
  fireEvent.click(screen.getByText('Sign up'));
  expect(screen.getByPlaceholderText('e.g. Roshni')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Create Account' })).toBeInTheDocument();
});
