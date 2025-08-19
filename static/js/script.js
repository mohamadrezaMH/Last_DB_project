// توابع کمکی JavaScript

document.querySelectorAll('.progress-bar').forEach(bar => {
    bar.style.width = bar.dataset.width + '%';
});


// فرمت اعداد با کاما
function formatNumber(number) {
    return new Intl.NumberFormat('fa-IR').format(number);
}

// تاریخ شمسی (اختیاری)
function toPersianDate(gregorianDate) {
    // پیاده‌سازی تبدیل تاریخ میلادی به شمسی
    // این بخش می‌تواند با کتابخانه‌ای مثل moment-jalaali تکمیل شود
    return gregorianDate;
}

// مدیریت notifications
function showNotification(message, type = 'info') {
    const alertClass = {
        'success': 'alert-success',
        'error': 'alert-danger',
        'warning': 'alert-warning',
        'info': 'alert-info'
    }[type] || 'alert-info';
    
    const notification = `
        <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    // اضافه کردن notification به بالای صفحه
    $('.container').prepend(notification);
    
    // حذف خودکار پس از 5 ثانیه
    setTimeout(() => {
        $('.alert').alert('close');
    }, 5000);
}

// مدیریت فرم‌ها
function setupFormValidation() {
    // اعتبارسنجی فرم ثبت‌نام
    $('#registerForm').on('submit', function(e) {
        const password = $('#password').val();
        const confirmPassword = $('#confirm_password').val();
        
        if (password !== confirmPassword) {
            e.preventDefault();
            showNotification('رمز عبور و تأیید آن مطابقت ندارند', 'error');
            return false;
        }
        
        if (password.length < 6) {
            e.preventDefault();
            showNotification('رمز عبور باید حداقل 6 کاراکتر باشد', 'error');
            return false;
        }
    });
}

// مدیریت جستجو
function setupSearch() {
    let searchTimeout;
    
    $('#searchInput').on('input', function() {
        clearTimeout(searchTimeout);
        const query = $(this).val().trim();
        
        if (query.length < 2) {
            $('#searchResults').hide();
            return;
        }
        
        searchTimeout = setTimeout(() => {
            $.get('/api/search', { q: query })
                .done(function(data) {
                    displaySearchResults(data);
                })
                .fail(function() {
                    showNotification('خطا در جستجو', 'error');
                });
        }, 300);
    });
}

function displaySearchResults(results) {
    const container = $('#searchResults');
    
    if (results.length === 0) {
        container.html('<div class="list-group-item">هیچ نتیجه‌ای یافت نشد</div>').show();
        return;
    }
    
    let html = '';
    results.forEach(movie => {
        html += `
            <a href="#" class="list-group-item list-group-item-action search-result-item" 
               data-movie-id="${movie._id}">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <h6 class="mb-0">${movie.title}</h6>
                        <small class="text-muted">${movie.release_year}</small>
                    </div>
                    <span class="badge bg-primary">${movie.genres.join(', ')}</span>
                </div>
            </a>
        `;
    });
    
    container.html(html).show();
}

// مدیریت فیلم‌ها
function setupMovieManagement() {
    // افزودن فیلم
    $(document).on('click', '.add-movie-btn', function() {
        const movieId = $(this).data('movie-id');
        addToWatched(movieId);
    });
    
    // حذف فیلم
    $(document).on('click', '.remove-movie-btn', function() {
        const movieId = $(this).data('movie-id');
        removeFromWatched(movieId);
    });
}

function addToWatched(movieId) {
    $.post('/api/add_watched', { movie_id: movieId })
        .done(function(response) {
            if (response.status === 'success') {
                showNotification('فیلم با موفقیت اضافه شد', 'success');
                // به‌روزرسانی UI
                setTimeout(() => location.reload(), 1000);
            }
        })
        .fail(function() {
            showNotification('خطا در افزودن فیلم', 'error');
        });
}

function removeFromWatched(movieId) {
    if (!confirm('آیا مطمئنید که می‌خواهید این فیلم را حذف کنید؟')) {
        return;
    }
    
    $.post('/api/remove_watched', { movie_id: movieId })
        .done(function(response) {
            if (response.status === 'success') {
                showNotification('فیلم با موفقیت حذف شد', 'success');
                // به‌روزرسانی UI
                setTimeout(() => location.reload(), 1000);
            }
        })
        .fail(function() {
            showNotification('خطا در حذف فیلم', 'error');
        });
}

// مدیریت پیشنهادات
function setupRecommendations() {
    $(document).on('click', '.add-recommendation-btn', function() {
        const movieId = $(this).data('movie-id');
        addToWatched(movieId);
    });
}

// مقداردهی اولیه وقتی DOM آماده است
$(document).ready(function() {
    console.log('سیستم پیشنهاد فیلم بارگذاری شد');
    
    // راه‌اندازی کامپوننت‌ها
    setupFormValidation();
    setupSearch();
    setupMovieManagement();
    setupRecommendations();
    
    // اعمال فرمت اعداد
    $('.format-number').each(function() {
        const number = parseInt($(this).text());
        if (!isNaN(number)) {
            $(this).text(formatNumber(number));
        }
    });
    
    // مدیریت alertهای اتوماتیک
    window.setTimeout(function() {
        $('.alert').not('.alert-permanent').alert('close');
    }, 5000);
});

// تابع برای نمایش loading state
function setLoadingState(element, isLoading) {
    if (isLoading) {
        element.prop('disabled', true);
        element.data('original-text', element.html());
        element.html('<span class="spinner-border spinner-border-sm" role="status"></span> در حال پردازش...');
    } else {
        element.prop('disabled', false);
        element.html(element.data('original-text'));
    }
}

// مدیریت خطاهای global
$(document).ajaxError(function(event, jqXHR, ajaxSettings, thrownError) {
    if (jqXHR.status === 401) {
        showNotification('لطفاً ابتدا وارد سیستم شوید', 'error');
        window.location.href = '/login';
    } else if (jqXHR.status === 500) {
        showNotification('خطای سرور. لطفاً بعداً تلاش کنید', 'error');
    }
});

// اضافه کردن format_number به Jinja2 filters (از طریق Flask)
// این قسمت در سمت سرور باید پیاده‌سازی شود