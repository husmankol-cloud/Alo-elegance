// HERO SLIDESHOW WITH FADE
const slides = document.querySelectorAll(".hero-slide");
let currentSlide = 0;

function showSlide(index){
  slides.forEach((slide,i)=> slide.classList.remove("active"));
  slides[index].classList.add("active");
}

setInterval(()=>{
  currentSlide = (currentSlide+1) % slides.length;
  showSlide(currentSlide);
},4000);

// MODAL LIGHTBOX FOR IMAGES & VIDEOS
document.querySelectorAll('.product-card img, .product-card video').forEach(el=>{
  el.addEventListener('click', function(){
    const modal = document.getElementById('modal');
    const content = document.getElementById('modal-content');
    modal.style.display='block';
    if(this.tagName==='IMG'){
      content.innerHTML=`<img src="${this.src}" style="width:100%">`;
    } else if(this.tagName==='VIDEO'){
      content.innerHTML=`<video src="${this.currentSrc}" controls autoplay style="width:100%"></video>`;
    }
  });
});
document.querySelector('.close').addEventListener('click', function(){
  document.getElementById('modal').style.display='none';
});
window.addEventListener('click', function(e){
  if(e.target.id==='modal') e.target.style.display='none';
});

// OPTIONAL: PARALLAX SCROLL
window.addEventListener('scroll', function(){
  const hero = document.querySelector('.hero');
  let offset = window.pageYOffset;
  hero.style.backgroundPositionY = offset * 0.5 + "px";
});
