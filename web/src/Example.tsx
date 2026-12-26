/** Shows a new visitor what one answer gets them. */
export function Example() {
  return (
    <figure className="example">
      <figcaption>An example</figcaption>
      <dl>
        <dt className="from-coach">Coach</dt>
        <dd className="question">What did you do yesterday?</dd>
        <dt className="from-you">You</dt>
        <dd>
          Yesterday <s>I have went</s> to my cousin's wedding.
        </dd>
        <dt className="from-coach">One thing to improve</dt>
        <dd>
          Yesterday <mark>I went</mark> to my cousin's wedding.
        </dd>
        <dt className="from-you">You, the second time</dt>
        <dd>Yesterday I went to my cousin's wedding.</dd>
      </dl>
    </figure>
  )
}
