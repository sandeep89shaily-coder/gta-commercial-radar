/* No analytics, cookies, third-party SDKs, or email submissions. */
(function () {
  "use strict";
  var year = document.getElementById("year");
  if (year) year.textContent = String(new Date().getFullYear());

  var form = document.getElementById("sample-form");
  if (!form) return;
  var submit = form.querySelector('button[type="submit"]');
  if (submit) submit.disabled = false;
  var draft = document.getElementById("request-draft");
  var message = document.getElementById("request-message");
  var copy = document.getElementById("request-copy");
  var feedback = document.getElementById("request-feedback");
  if (copy && message && feedback) copy.addEventListener("click", async function () {
    try {
      await navigator.clipboard.writeText(message.value);
      feedback.textContent = "Request text copied. Paste it into an email to info@comintel.ca and send it.";
    } catch (_) {
      message.focus(); message.select();
      feedback.textContent = "Request text selected. Copy it manually and email info@comintel.ca.";
    }
  });
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var emailField = document.getElementById("lead-email");
    var companyField = document.getElementById("lead-company");
    var productsField = document.getElementById("lead-products");
    var sectorField = document.getElementById("lead-sector");
    var marketField = document.getElementById("lead-market");
    var intelligenceField = document.getElementById("lead-intelligence");
    var feedback = document.getElementById("request-feedback");

    if (!emailField || !sectorField || !marketField || !feedback) return;
    if (!emailField.value.trim() || !emailField.checkValidity()) {
      emailField.setCustomValidity("Enter a valid email address to request the sample.");
      emailField.reportValidity();
      feedback.textContent = "Please enter a valid work email.";
      emailField.setCustomValidity("");
      return;
    }

    // The static website has no server, so there is no hidden or misleading
    // 'success' message. The visitor must explicitly send the email from
    // their own mail client to make a request.
    var subject = "ComIntel.ca sample research report request";
    var body = [
      "Hello ComIntel team,",
      "",
      "I would like to request a sample of your source-linked commercial intelligence report.",
      "",
      "Reply-to email: " + emailField.value.trim(),
      "Company: " + (companyField ? companyField.value.trim() : ""),
      "Products/services: " + (productsField ? productsField.value.trim() : ""),
      "My industry: " + sectorField.value,
      "Preferred market: " + marketField.value,
      "Intelligence required: " + (intelligenceField ? intelligenceField.value : "General sample"),
      "",
      "Please let me know which sample material is currently available.",
    ].join("\n");
    var mailto = "mailto:info@comintel.ca?subject=" +
      encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
    if (message && draft) {
      message.value = "Subject: " + subject + "\n\n" + body;
      draft.hidden = false;
    }
    feedback.textContent = "Your email application should open with a draft. Please press Send there to complete your request; nothing has been submitted automatically. If no email app opens, copy the text below and send it to info@comintel.ca.";
    // Report intent only after a valid email draft is prepared; never pass form values.
    document.dispatchEvent(new Event("comintel:sample-request-intent"));
    window.location.href = mailto;
  });
})();
