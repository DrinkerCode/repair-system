import json
from app.models.repair import RepairCategory, ClassificationLog

class ClassificationService:
    """Intelligent classification service based on keyword matching"""
    
    def __init__(self):
        self.categories = {}
        self.load_categories()
    
    def load_categories(self):
        """Load active categories from database"""
        categories = RepairCategory.query.filter_by(is_active=True).all()
        for cat in categories:
            self.categories[cat.category_name] = {
                'id': cat.id,
                'keywords': cat.get_keywords(),
                'weight': cat.priority_weight
            }
    
    def classify_request(self, title, description):
        """
        Classify repair request based on title and description
        
        Args:
            title: Request title
            description: Request description
            
        Returns:
            tuple: (category_id, category_name, confidence_score, matched_keywords)
        """
        # Combine title and description for analysis
        text = f"{title} {description}".lower()
        
        scores = {}
        matched_kws = {}
        
        # Calculate matching score for each category
        for category_name, category_info in self.categories.items():
            keywords = category_info['keywords']
            weight = category_info['weight']
            
            # Count matched keywords
            matched = [kw for kw in keywords if kw.lower() in text]
            if matched:
                score = len(matched) * weight
                scores[category_name] = score
                matched_kws[category_name] = matched
        
        # Return best match
        if scores:
            best_category = max(scores, key=scores.get)
            category_id = self.categories[best_category]['id']
            confidence = scores[best_category]
            matched = matched_kws[best_category]
            
            return category_id, best_category, confidence, matched
        
        # Default to "Other" category if no match
        other_cat = RepairCategory.query.filter_by(category_name='其他').first()
        if other_cat:
            return other_cat.id, '其他', 0, []
        
        # If no "Other" category exists, return first category
        first_cat = RepairCategory.query.filter_by(is_active=True).first()
        if first_cat:
            return first_cat.id, first_cat.category_name, 0, []
        
        return None, None, 0, []
    
    def save_classification_log(self, request_id, predicted_category, confidence, matched_keywords, method='rule'):
        """Save classification result to log"""
        log = ClassificationLog(
            request_id=request_id,
            predicted_category=predicted_category,
            confidence_score=confidence,
            matched_keywords=json.dumps(matched_keywords, ensure_ascii=False),
            classification_method=method
        )
        from app.extensions import db
        db.session.add(log)
        db.session.commit()
        return log
