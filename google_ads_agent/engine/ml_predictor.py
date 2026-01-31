"""
Machine Learning Performance Predictor

Implements ML models for predicting Google Ads performance and optimization outcomes.
"""

import logging
import pickle
import os
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from dataclasses import dataclass

from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, accuracy_score, classification_report
import joblib

from ..data.metrics import PerformanceMetrics

logger = logging.getLogger(__name__)


@dataclass
class MLPrediction:
    """Machine learning prediction result"""
    predicted_performance: Dict[str, float]
    confidence: float
    feature_importance: Dict[str, float]
    model_version: str
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


class MLPerformancePredictor:
    """
    Machine learning predictor for Google Ads performance
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize ML predictor
        
        Args:
            config: ML configuration
        """
        self.config = config
        self.models = {}
        self.scalers = {}
        self.encoders = {}
        self.feature_columns = {}
        
        # Model storage directory
        self.model_dir = config.get('model_dir', 'models')
        os.makedirs(self.model_dir, exist_ok=True)
        
        # Training data storage
        self.training_data = {
            'campaigns': [],
            'ad_groups': [],
            'keywords': []
        }
        
        # Load existing models if available
        self._load_models()
        
        logger.info("ML predictor initialized")
    
    def predict_campaign_performance(self, campaign_info: Dict[str, Any]) -> MLPrediction:
        """
        Predict campaign performance
        
        Args:
            campaign_info: Campaign data
            
        Returns:
            ML prediction
        """
        try:
            if 'campaign_performance' not in self.models:
                return self._create_empty_prediction('No trained campaign model')
            
            features = self._extract_campaign_features(campaign_info)
            feature_vector = self._prepare_feature_vector(features, 'campaign')
            
            if feature_vector is None:
                return self._create_empty_prediction('Invalid features')
            
            # Make predictions
            model = self.models['campaign_performance']
            scaler = self.scalers['campaign_performance']
            
            scaled_features = scaler.transform([feature_vector])
            predictions = model.predict(scaled_features)[0]
            
            # Calculate confidence based on model uncertainty
            confidence = self._calculate_prediction_confidence(
                model, scaled_features, 'campaign'
            )
            
            # Get feature importance
            feature_importance = dict(zip(
                self.feature_columns['campaign'],
                model.feature_importances_
            ))
            
            predicted_performance = {
                'predicted_ctr': max(0, predictions[0]),
                'predicted_conversion_rate': max(0, predictions[1]),
                'predicted_roas': max(0, predictions[2])
            }
            
            return MLPrediction(
                predicted_performance=predicted_performance,
                confidence=confidence,
                feature_importance=feature_importance,
                model_version=f"campaign_v{self._get_model_version('campaign')}"
            )
            
        except Exception as e:
            logger.error(f"Error predicting campaign performance: {str(e)}")
            return self._create_empty_prediction(str(e))
    
    def predict_ad_group_performance(self, ad_group_info: Dict[str, Any]) -> MLPrediction:
        """
        Predict ad group performance
        
        Args:
            ad_group_info: Ad group data
            
        Returns:
            ML prediction
        """
        try:
            if 'ad_group_performance' not in self.models:
                return self._create_empty_prediction('No trained ad group model')
            
            features = self._extract_ad_group_features(ad_group_info)
            feature_vector = self._prepare_feature_vector(features, 'ad_group')
            
            if feature_vector is None:
                return self._create_empty_prediction('Invalid features')
            
            model = self.models['ad_group_performance']
            scaler = self.scalers['ad_group_performance']
            
            scaled_features = scaler.transform([feature_vector])
            predictions = model.predict(scaled_features)[0]
            
            confidence = self._calculate_prediction_confidence(
                model, scaled_features, 'ad_group'
            )
            
            feature_importance = dict(zip(
                self.feature_columns['ad_group'],
                model.feature_importances_
            ))
            
            predicted_performance = {
                'predicted_ctr': max(0, predictions[0]),
                'predicted_conversion_rate': max(0, predictions[1]),
                'predicted_cost_per_click': max(0, predictions[2])
            }
            
            return MLPrediction(
                predicted_performance=predicted_performance,
                confidence=confidence,
                feature_importance=feature_importance,
                model_version=f"ad_group_v{self._get_model_version('ad_group')}"
            )
            
        except Exception as e:
            logger.error(f"Error predicting ad group performance: {str(e)}")
            return self._create_empty_prediction(str(e))
    
    def predict_keyword_performance(self, keyword_info: Dict[str, Any]) -> MLPrediction:
        """
        Predict keyword performance
        
        Args:
            keyword_info: Keyword data
            
        Returns:
            ML prediction
        """
        try:
            if 'keyword_performance' not in self.models:
                return self._create_empty_prediction('No trained keyword model')
            
            features = self._extract_keyword_features(keyword_info)
            feature_vector = self._prepare_feature_vector(features, 'keyword')
            
            if feature_vector is None:
                return self._create_empty_prediction('Invalid features')
            
            model = self.models['keyword_performance']
            scaler = self.scalers['keyword_performance']
            
            scaled_features = scaler.transform([feature_vector])
            predictions = model.predict(scaled_features)[0]
            
            confidence = self._calculate_prediction_confidence(
                model, scaled_features, 'keyword'
            )
            
            feature_importance = dict(zip(
                self.feature_columns['keyword'],
                model.feature_importances_
            ))
            
            predicted_performance = {
                'predicted_ctr': max(0, predictions[0]),
                'predicted_conversion_rate': max(0, predictions[1]),
                'predicted_quality_score': max(1, min(10, predictions[2]))
            }
            
            return MLPrediction(
                predicted_performance=predicted_performance,
                confidence=confidence,
                feature_importance=feature_importance,
                model_version=f"keyword_v{self._get_model_version('keyword')}"
            )
            
        except Exception as e:
            logger.error(f"Error predicting keyword performance: {str(e)}")
            return self._create_empty_prediction(str(e))
    
    def train_models(self, training_data: Dict[str, List[Dict[str, Any]]]):
        """
        Train ML models with historical data
        
        Args:
            training_data: Historical performance data
        """
        try:
            logger.info("Starting ML model training")
            
            # Train campaign model
            if training_data.get('campaigns'):
                self._train_campaign_model(training_data['campaigns'])
            
            # Train ad group model
            if training_data.get('ad_groups'):
                self._train_ad_group_model(training_data['ad_groups'])
            
            # Train keyword model
            if training_data.get('keywords'):
                self._train_keyword_model(training_data['keywords'])
            
            # Save models
            self._save_models()
            
            logger.info("ML model training completed")
            
        except Exception as e:
            logger.error(f"Error training models: {str(e)}")
    
    def _train_campaign_model(self, campaign_data: List[Dict[str, Any]]):
        """Train campaign performance model"""
        try:
            logger.info(f"Training campaign model with {len(campaign_data)} samples")
            
            # Prepare training data
            features_list = []
            targets_list = []
            
            for record in campaign_data:
                features = self._extract_campaign_features(record)
                metrics = record.get('metrics', PerformanceMetrics())
                
                if features and metrics.impressions > 0:
                    features_list.append(features)
                    targets_list.append([
                        metrics.ctr,
                        metrics.conversion_rate,
                        metrics.roas
                    ])
            
            if len(features_list) < 10:  # Minimum samples
                logger.warning("Insufficient data to train campaign model")
                return
            
            # Convert to DataFrame and prepare features
            df_features = pd.DataFrame(features_list)
            feature_columns = df_features.select_dtypes(include=[np.number]).columns.tolist()
            
            X = df_features[feature_columns].fillna(0)
            y = np.array(targets_list)
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            # Scale features
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            # Train model
            model = RandomForestRegressor(
                n_estimators=100,
                random_state=42,
                max_depth=10
            )
            model.fit(X_train_scaled, y_train)
            
            # Evaluate model
            y_pred = model.predict(X_test_scaled)
            mse = mean_squared_error(y_test, y_pred)
            logger.info(f"Campaign model MSE: {mse:.4f}")
            
            # Store model and metadata
            self.models['campaign_performance'] = model
            self.scalers['campaign_performance'] = scaler
            self.feature_columns['campaign'] = feature_columns
            
        except Exception as e:
            logger.error(f"Error training campaign model: {str(e)}")
    
    def _train_ad_group_model(self, ad_group_data: List[Dict[str, Any]]):
        """Train ad group performance model"""
        try:
            logger.info(f"Training ad group model with {len(ad_group_data)} samples")
            
            features_list = []
            targets_list = []
            
            for record in ad_group_data:
                features = self._extract_ad_group_features(record)
                metrics = record.get('metrics', PerformanceMetrics())
                
                if features and metrics.impressions > 0:
                    features_list.append(features)
                    targets_list.append([
                        metrics.ctr,
                        metrics.conversion_rate,
                        metrics.cpc
                    ])
            
            if len(features_list) < 10:
                logger.warning("Insufficient data to train ad group model")
                return
            
            df_features = pd.DataFrame(features_list)
            feature_columns = df_features.select_dtypes(include=[np.number]).columns.tolist()
            
            X = df_features[feature_columns].fillna(0)
            y = np.array(targets_list)
            
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            model = RandomForestRegressor(
                n_estimators=100,
                random_state=42,
                max_depth=10
            )
            model.fit(X_train_scaled, y_train)
            
            y_pred = model.predict(X_test_scaled)
            mse = mean_squared_error(y_test, y_pred)
            logger.info(f"Ad group model MSE: {mse:.4f}")
            
            self.models['ad_group_performance'] = model
            self.scalers['ad_group_performance'] = scaler
            self.feature_columns['ad_group'] = feature_columns
            
        except Exception as e:
            logger.error(f"Error training ad group model: {str(e)}")
    
    def _train_keyword_model(self, keyword_data: List[Dict[str, Any]]):
        """Train keyword performance model"""
        try:
            logger.info(f"Training keyword model with {len(keyword_data)} samples")
            
            features_list = []
            targets_list = []
            
            for record in keyword_data:
                features = self._extract_keyword_features(record)
                metrics = record.get('metrics', PerformanceMetrics())
                quality_score = record.get('quality_score', 5)
                
                if features and metrics.impressions > 0:
                    features_list.append(features)
                    targets_list.append([
                        metrics.ctr,
                        metrics.conversion_rate,
                        quality_score
                    ])
            
            if len(features_list) < 10:
                logger.warning("Insufficient data to train keyword model")
                return
            
            df_features = pd.DataFrame(features_list)
            feature_columns = df_features.select_dtypes(include=[np.number]).columns.tolist()
            
            X = df_features[feature_columns].fillna(0)
            y = np.array(targets_list)
            
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            model = RandomForestRegressor(
                n_estimators=100,
                random_state=42,
                max_depth=10
            )
            model.fit(X_train_scaled, y_train)
            
            y_pred = model.predict(X_test_scaled)
            mse = mean_squared_error(y_test, y_pred)
            logger.info(f"Keyword model MSE: {mse:.4f}")
            
            self.models['keyword_performance'] = model
            self.scalers['keyword_performance'] = scaler
            self.feature_columns['keyword'] = feature_columns
            
        except Exception as e:
            logger.error(f"Error training keyword model: {str(e)}")
    
    def _extract_campaign_features(self, campaign_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract features from campaign data"""
        try:
            metrics = campaign_info.get('metrics', PerformanceMetrics())
            
            features = {
                'impressions': metrics.impressions,
                'clicks': metrics.clicks,
                'cost': metrics.cost,
                'conversions': metrics.conversions,
                'conversion_value': metrics.conversion_value,
                'ctr': metrics.ctr,
                'cpc': metrics.cpc,
                'conversion_rate': metrics.conversion_rate,
                'cost_per_conversion': metrics.cost_per_conversion,
                'roas': metrics.roas,
                
                # Campaign attributes
                'campaign_type_search': 1 if campaign_info.get('type') == 'SEARCH' else 0,
                'campaign_type_display': 1 if campaign_info.get('type') == 'DISPLAY' else 0,
                'campaign_type_shopping': 1 if campaign_info.get('type') == 'SHOPPING' else 0,
                'campaign_status_enabled': 1 if campaign_info.get('status') == 'ENABLED' else 0,
                
                # Time-based features
                'day_of_week': datetime.now().weekday(),
                'hour_of_day': datetime.now().hour,
                'is_weekend': 1 if datetime.now().weekday() >= 5 else 0,
            }
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting campaign features: {str(e)}")
            return None
    
    def _extract_ad_group_features(self, ad_group_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract features from ad group data"""
        try:
            metrics = ad_group_info.get('metrics', PerformanceMetrics())
            
            features = {
                'impressions': metrics.impressions,
                'clicks': metrics.clicks,
                'cost': metrics.cost,
                'conversions': metrics.conversions,
                'ctr': metrics.ctr,
                'cpc': metrics.cpc,
                'conversion_rate': metrics.conversion_rate,
                'cost_per_conversion': metrics.cost_per_conversion,
                
                # Ad group attributes
                'cpc_bid': ad_group_info.get('cpc_bid_micros', 0) / 1_000_000,
                'ad_group_status_enabled': 1 if ad_group_info.get('status') == 'ENABLED' else 0,
                
                # Context features
                'day_of_week': datetime.now().weekday(),
                'hour_of_day': datetime.now().hour,
                'is_weekend': 1 if datetime.now().weekday() >= 5 else 0,
            }
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting ad group features: {str(e)}")
            return None
    
    def _extract_keyword_features(self, keyword_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract features from keyword data"""
        try:
            metrics = keyword_info.get('metrics', PerformanceMetrics())
            
            features = {
                'impressions': metrics.impressions,
                'clicks': metrics.clicks,
                'cost': metrics.cost,
                'conversions': metrics.conversions,
                'ctr': metrics.ctr,
                'cpc': metrics.cpc,
                'conversion_rate': metrics.conversion_rate,
                'cost_per_conversion': metrics.cost_per_conversion,
                
                # Keyword attributes
                'cpc_bid': keyword_info.get('cpc_bid_micros', 0) / 1_000_000,
                'quality_score': keyword_info.get('quality_score', 5),
                'search_impression_share': keyword_info.get('search_impression_share', 0),
                
                # Keyword text features
                'keyword_length': len(keyword_info.get('text', '')),
                'keyword_word_count': len(keyword_info.get('text', '').split()),
                
                # Match type features
                'match_type_exact': 1 if keyword_info.get('match_type') == 'EXACT' else 0,
                'match_type_phrase': 1 if keyword_info.get('match_type') == 'PHRASE' else 0,
                'match_type_broad': 1 if keyword_info.get('match_type') == 'BROAD' else 0,
                
                'keyword_status_enabled': 1 if keyword_info.get('status') == 'ENABLED' else 0,
                
                # Context features
                'day_of_week': datetime.now().weekday(),
                'hour_of_day': datetime.now().hour,
                'is_weekend': 1 if datetime.now().weekday() >= 5 else 0,
            }
            
            return features
            
        except Exception as e:
            logger.error(f"Error extracting keyword features: {str(e)}")
            return None
    
    def _prepare_feature_vector(self, features: Dict[str, Any], entity_type: str) -> Optional[List[float]]:
        """Prepare feature vector for model prediction"""
        try:
            if entity_type not in self.feature_columns:
                return None
            
            feature_vector = []
            for column in self.feature_columns[entity_type]:
                value = features.get(column, 0)
                # Handle any non-numeric values
                if isinstance(value, (int, float)):
                    feature_vector.append(float(value))
                else:
                    feature_vector.append(0.0)
            
            return feature_vector
            
        except Exception as e:
            logger.error(f"Error preparing feature vector: {str(e)}")
            return None
    
    def _calculate_prediction_confidence(
        self, 
        model, 
        features: np.ndarray, 
        entity_type: str
    ) -> float:
        """Calculate prediction confidence"""
        try:
            # Use ensemble variance as uncertainty measure
            if hasattr(model, 'estimators_'):
                predictions = np.array([
                    estimator.predict(features) 
                    for estimator in model.estimators_
                ])
                variance = np.var(predictions, axis=0)
                # Convert variance to confidence (lower variance = higher confidence)
                confidence = 1.0 / (1.0 + np.mean(variance))
                return min(0.95, max(0.1, confidence))
            else:
                return 0.5  # Default confidence for non-ensemble models
                
        except Exception as e:
            logger.error(f"Error calculating prediction confidence: {str(e)}")
            return 0.5
    
    def _create_empty_prediction(self, reason: str) -> MLPrediction:
        """Create empty prediction with reason"""
        return MLPrediction(
            predicted_performance={},
            confidence=0.0,
            feature_importance={},
            model_version=f"no_model_{reason}"
        )
    
    def _get_model_version(self, entity_type: str) -> str:
        """Get model version"""
        return datetime.now().strftime("%Y%m%d")
    
    def _save_models(self):
        """Save trained models to disk"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            for model_name, model in self.models.items():
                model_path = os.path.join(self.model_dir, f"{model_name}_{timestamp}.joblib")
                joblib.dump(model, model_path)
                
            for scaler_name, scaler in self.scalers.items():
                scaler_path = os.path.join(self.model_dir, f"{scaler_name}_scaler_{timestamp}.joblib")
                joblib.dump(scaler, scaler_path)
                
            # Save feature columns
            metadata = {
                'feature_columns': self.feature_columns,
                'timestamp': timestamp
            }
            metadata_path = os.path.join(self.model_dir, f"metadata_{timestamp}.pickle")
            with open(metadata_path, 'wb') as f:
                pickle.dump(metadata, f)
                
            logger.info(f"Models saved with timestamp {timestamp}")
            
        except Exception as e:
            logger.error(f"Error saving models: {str(e)}")
    
    def _load_models(self):
        """Load latest models from disk"""
        try:
            if not os.path.exists(self.model_dir):
                return
            
            # Find latest metadata file
            metadata_files = [f for f in os.listdir(self.model_dir) if f.startswith('metadata_')]
            if not metadata_files:
                return
                
            latest_metadata = sorted(metadata_files)[-1]
            timestamp = latest_metadata.replace('metadata_', '').replace('.pickle', '')
            
            # Load metadata
            metadata_path = os.path.join(self.model_dir, latest_metadata)
            with open(metadata_path, 'rb') as f:
                metadata = pickle.load(f)
            
            self.feature_columns = metadata['feature_columns']
            
            # Load models
            for model_name in ['campaign_performance', 'ad_group_performance', 'keyword_performance']:
                model_path = os.path.join(self.model_dir, f"{model_name}_{timestamp}.joblib")
                if os.path.exists(model_path):
                    self.models[model_name] = joblib.load(model_path)
                    
                scaler_path = os.path.join(self.model_dir, f"{model_name}_scaler_{timestamp}.joblib")
                if os.path.exists(scaler_path):
                    self.scalers[model_name] = joblib.load(scaler_path)
            
            logger.info(f"Loaded models from {timestamp}")
            
        except Exception as e:
            logger.error(f"Error loading models: {str(e)}")
    
    def is_trained(self) -> bool:
        """Check if models are trained"""
        return len(self.models) > 0
    
    def update_with_outcome(self, decision_record: Dict[str, Any]):
        """Update models with decision outcome for continuous learning"""
        try:
            # This could be used to implement online learning
            # For now, we'll just log the outcome for future training
            
            decision = decision_record['decision']
            actual_impact = decision_record['actual_impact']
            
            # Store outcome for future retraining
            outcome_data = {
                'entity_type': decision.entity_type,
                'entity_id': decision.entity_id,
                'action': decision.action.value,
                'actual_impact': actual_impact,
                'timestamp': datetime.utcnow()
            }
            
            # This could be stored in database for future model retraining
            logger.info(f"Outcome recorded for {decision.entity_id}")
            
        except Exception as e:
            logger.error(f"Error updating with outcome: {str(e)}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about loaded models"""
        try:
            model_info = {
                'loaded_models': list(self.models.keys()),
                'feature_counts': {
                    entity_type: len(features) 
                    for entity_type, features in self.feature_columns.items()
                },
                'model_directory': self.model_dir,
                'is_trained': self.is_trained()
            }
            
            # Add model-specific info
            for model_name, model in self.models.items():
                if hasattr(model, 'n_estimators'):
                    model_info[f'{model_name}_estimators'] = model.n_estimators
                if hasattr(model, 'feature_importances_'):
                    model_info[f'{model_name}_top_features'] = dict(zip(
                        self.feature_columns.get(model_name.replace('_performance', ''), []),
                        model.feature_importances_
                    ))
            
            return model_info
            
        except Exception as e:
            logger.error(f"Error getting model info: {str(e)}")
            return {}