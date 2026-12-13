
export default async function FetchData() {
  const response = await fetch(`${process.env.BACKEND_URL}/health`);
  if(!response.ok){
    throw new Error("Something went wrong")
  }
  const result = await response.json();

  return (
    <div>
      <p>{JSON.stringify(result)}</p>
    </div>
  );
}