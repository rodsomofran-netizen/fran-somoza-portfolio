// Any address that does not exist ends here (see "rewrites" in vercel.json) and goes to the home page.
// Temporary redirect on purpose: the address can be used for a new page later.
module.exports = (req, res) => {
  res.statusCode = 307;
  res.setHeader('Location', 'https://fransomoza.com/');
  res.setHeader('Cache-Control', 'no-store');
  res.end();
};
