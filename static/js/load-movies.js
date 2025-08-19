const fs = require('fs');

// خواندن فایل به صورت خط به خط
const fileContent = fs.readFileSync('C:/Users/ASUS/Desktop/DB_Project/dataset/movies.json', 'utf8');
const lines = fileContent.split('\n').filter(line => line.trim());

// تبدیل هر خط به JSON
const data = lines.map(line => {
    try {
        return JSON.parse(line);
    } catch (error) {
        console.error('Error parsing line:', line);
        throw error;
    }
});

db = connect('127.0.0.1:27017/movieDB');
db.movies.insertMany(data);
print('Inserted', data.length, 'movies');