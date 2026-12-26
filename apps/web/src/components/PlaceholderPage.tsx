type Props = { title: string; body: string };

// Temporary stand-in until each page is built in its own task.
export function PlaceholderPage({ title, body }: Props) {
  return (
    <div className="container page">
      <h1>{title}</h1>
      <p>{body}</p>
    </div>
  );
}