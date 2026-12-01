"""
API Serializers for homepage content (banners and featured sections)
"""
from rest_framework import serializers
from core.models import Banner, FeaturedSection
from catalog.models import Category, Brand
from .catalog import ProductListSerializer


class HomepageProductSerializer(serializers.ModelSerializer):
    """Simplified product serializer for homepage"""
    primary_image = serializers.SerializerMethodField()
    is_on_sale = serializers.SerializerMethodField()
    discount_percentage = serializers.SerializerMethodField()
    
    class Meta:
        from catalog.models import Product
        model = Product
        fields = ['id', 'title', 'slug', 'price', 'sale_price', 'primary_image', 'is_on_sale', 'discount_percentage']
    
    def get_primary_image(self, obj):
        """Get primary product image URL with robust fallback"""
        request = self.context.get('request')
        image = (
            obj.images.filter(position=0).first()
            or obj.images.order_by('position').first()
            or obj.images.first()
        )
        if image and image.image:
            return request.build_absolute_uri(image.image.url) if request else image.image.url

        variant = obj.variants.filter(image__isnull=False).exclude(image='').first()
        if variant and variant.image:
            return request.build_absolute_uri(variant.image.url) if request else variant.image.url

        return None
    
    def get_is_on_sale(self, obj):
        """Check if product or any variant is on sale"""
        if obj.sale_price is not None and obj.sale_price < obj.price:
            return True
        return any(
            v.sale_price is not None and v.sale_price < v.price
            for v in obj.variants.all()
        )

    def get_discount_percentage(self, obj):
        """Calculate maximum discount percentage"""
        discounts = []
        if obj.sale_price and obj.sale_price < obj.price:
            discounts.append(((obj.price - obj.sale_price) / obj.price) * 100)
        for variant in obj.variants.all():
            if variant.sale_price and variant.sale_price < variant.price:
                discounts.append(((variant.price - variant.sale_price) / variant.price) * 100)
        return round(max(discounts), 0) if discounts else None


class HomepageCategorySerializer(serializers.ModelSerializer):
    """Simplified category serializer for homepage"""
    image_url = serializers.SerializerMethodField()
    product_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'image_url', 'product_count']
    
    def get_image_url(self, obj):
        """Get category image URL"""
        if obj.image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None
    
    def get_product_count(self, obj):
        """Get active product count for category"""
        request = self.context.get('request')
        watch_pref = request.headers.get('X-Watch-Pref', 'authentic') if request else 'authentic'
        # Check if preference is explicitly 'replica', otherwise treat as authentic
        is_authentic = watch_pref != 'replica'
        return obj.products.filter(is_active=True, authentic=is_authentic).count()


class HomepageBrandSerializer(serializers.ModelSerializer):
    """Simplified brand serializer for homepage"""
    logo_url = serializers.SerializerMethodField()
    product_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Brand
        fields = ['id', 'name', 'slug', 'description', 'logo_url', 'website', 'product_count']
    
    def get_logo_url(self, obj):
        """Get brand logo URL"""
        if obj.logo:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.logo.url) if request else obj.logo.url
        return None
    
    def get_product_count(self, obj):
        """Get active product count for brand"""
        request = self.context.get('request')
        watch_pref = request.headers.get('X-Watch-Pref', 'authentic') if request else 'authentic'
        # Check if preference is explicitly 'replica', otherwise treat as authentic
        is_authentic = watch_pref != 'replica'
        return obj.products.filter(is_active=True, authentic=is_authentic).count()


class BannerLinkProductSerializer(serializers.Serializer):
    """Serializer for banner linked product"""
    id = serializers.IntegerField()
    title = serializers.CharField()
    slug = serializers.CharField()


class BannerSerializer(serializers.ModelSerializer):
    """Serializer for Homepage Banners"""
    image_mobile = serializers.ImageField(source='mobile_image', read_only=True)
    link_product = BannerLinkProductSerializer(read_only=True)
    
    class Meta:
        model = Banner
        fields = [
            'id', 'title', 'subtitle', 'image', 'image_mobile',
            'video', 'video_url',
            'link_product', 'button_text', 'display_order'
        ]


class FeaturedSectionSerializer(serializers.ModelSerializer):
    """Serializer for Featured Sections with manually selected products"""
    products = serializers.SerializerMethodField()
    
    class Meta:
        model = FeaturedSection
        fields = ['id', 'title', 'subtitle', 'section_type', 'products']
    
    def get_products(self, obj):
        """Get products based on section type"""
        request = self.context.get('request')
        watch_pref = request.headers.get('X-Watch-Pref', 'authentic') if request else 'authentic'
        # Pass the actual preference value to get_products
        products = obj.get_products(watch_pref=watch_pref)
        return HomepageProductSerializer(
            products,
            many=True,
            context=self.context
        ).data
